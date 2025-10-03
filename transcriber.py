import torch
from transformers import pipeline
import librosa
import numpy as np
import os
from typing import Callable, Optional

class KazakhTranscriber:
    def __init__(self):
        self.model_name = "abilmansplus/whisper-turbo-ksc2"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.pipe = None
        self.chunk_length_s = 30
        self.stride_length_s = 1
        self.sample_rate = 16000
        
        self._load_model()
    
    def _load_model(self):
        try:
            self.pipe = pipeline(
                "automatic-speech-recognition",
                model=self.model_name,
                device=0 if self.device == "cuda" else -1,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                return_timestamps=True,
                chunk_length_s=self.chunk_length_s,
                stride_length_s=self.stride_length_s,
                ignore_warning=True
            )
            print(f"Model loaded successfully on {self.device}")
        except Exception as e:
            raise RuntimeError(f"Failed to load model: {str(e)}")
    
    def _load_audio(self, file_path: str) -> tuple:
        """Load and preprocess audio file"""
        try:
            # Load audio with librosa
            audio, original_sr = librosa.load(file_path, sr=None)
            
            # Resample to 16kHz if necessary
            if original_sr != self.sample_rate:
                audio = librosa.resample(audio, orig_sr=original_sr, target_sr=self.sample_rate)
            
            # Convert to float32 if needed
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)
            
            duration = len(audio) / self.sample_rate
            return audio, duration
            
        except Exception as e:
            raise RuntimeError(f"Failed to load audio file: {str(e)}")
    
    def _validate_audio_file(self, file_path: str) -> bool:
        """Validate if the file is a supported audio format"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")
        
        supported_extensions = ['.wav', '.mp3', '.m4a', '.flac']
        file_ext = os.path.splitext(file_path.lower())[1]
        
        if file_ext not in supported_extensions:
            raise ValueError(f"Unsupported audio format: {file_ext}")
        
        return True
    
    
    def transcribe(self, file_path: str, progress_callback: Optional[Callable[[float], None]] = None) -> str:
        try:
            self._validate_audio_file(file_path)
            
            if progress_callback:
                progress_callback(10)
            
            audio, duration = self._load_audio(file_path)
            
            if progress_callback:
                progress_callback(20)
            
            # Use pipeline for all audio lengths - it handles chunking internally
            try:
                result = self.pipe(
                    audio,
                    return_timestamps=False,
                    generate_kwargs={"task": "transcribe", "language": "kk"}
                )
                transcription = result["text"]
                
                if progress_callback:
                    progress_callback(100)
                    
            except Exception as e:
                # Fallback without language specification
                try:
                    result = self.pipe(audio, return_timestamps=False)
                    transcription = result["text"]
                    
                    if progress_callback:
                        progress_callback(100)
                        
                except Exception as e2:
                    raise RuntimeError(f"Transcription failed: {str(e2)}")
            
            transcription = transcription.strip()
            return transcription
            
        except Exception as e:
            raise RuntimeError(f"Transcription failed: {str(e)}")
    
    def get_model_info(self) -> dict:
        """Get information about the loaded model"""
        return {
            "model_name": self.model_name,
            "device": self.device,
            "sample_rate": self.sample_rate,
            "chunk_length": self.chunk_length_s,
            "stride_length": self.stride_length_s
        }