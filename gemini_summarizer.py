import os
import configparser
from typing import Optional, Dict, Any

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    def load_dotenv():
        pass

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

class GeminiSummarizer:
    
    def __init__(self, config_path: str = "config.ini"):
        self.model = None
        self.api_key = None
        self.config_path = config_path
        
        if not GEMINI_AVAILABLE:
            return
        
        self.api_key = self._get_api_key()
        
        if self.api_key:
            self.configure_api(self.api_key)

    def _get_api_key(self) -> Optional[str]:
        config_key = self._get_key_from_config()
        if config_key:
            return config_key
        
        env_key = os.getenv('GOOGLE_API_KEY')
        if env_key and env_key != 'your_google_api_key_here':
            return env_key
            
        return None

    def _get_key_from_config(self) -> Optional[str]:
        if not os.path.exists(self.config_path):
            return None
            
        config = configparser.ConfigParser()
        
        try:
            config.read(self.config_path)
            
            if 'API' not in config.sections():
                return None
                
            key = config.get('API', 'GOOGLE_API_KEY', fallback=None)
            
            if key and key not in ['your_key_here', '', None, 'your_actual_api_key_here']:
                return key
                
        except (configparser.NoSectionError, configparser.NoOptionError):
            pass
        except Exception:
            pass
            
        return None

    def save_api_key(self, api_key: str) -> bool:
        try:
            if not api_key or len(api_key) < 20:
                return False
            
            config = configparser.ConfigParser()
            
            if os.path.exists(self.config_path):
                config.read(self.config_path)
            
            if 'API' not in config:
                config['API'] = {}
            
            config['API']['GOOGLE_API_KEY'] = api_key
            
            with open(self.config_path, 'w', encoding='utf-8') as configfile:
                config.write(configfile)
            
            return self.configure_api(api_key)
            
        except Exception:
            return False

    def configure_api(self, api_key: str) -> bool:
        if not GEMINI_AVAILABLE:
            return False
            
        self.api_key = api_key
        
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
            
            test_response = self.model.generate_content("Test")
            
            if test_response and test_response.text:
                return True
            else:
                self.model = None
                self.api_key = None
                return False
            
        except Exception:
            self.model = None
            self.api_key = None
            return False

    def prompt_for_api_key(self) -> bool:
        api_key = input("Enter Google API key: ").strip()
        
        if not api_key:
            return False
        
        return self.save_api_key(api_key)

    def update_api_key(self, new_api_key: str) -> bool:
        return self.save_api_key(new_api_key)

    def is_available(self) -> bool:
        return self.model is not None

    def summarize_transcript(self, text: str, language: str = "kk") -> Dict[str, Any]:
        if not self.is_available():
            return {
                'success': False,
                'error': 'Gemini AI not available or not configured',
                'summary': None,
                'needs_api_key': True
            }
        
        if not text or len(text.strip()) < 50:
            return {
                'success': False,
                'error': 'Text too short to summarize (minimum 50 characters)',
                'summary': None
            }
        
        try:
            if language == "kk":
                prompt = self._create_kazakh_prompt(text)
            elif language == "ru":
                prompt = self._create_russian_prompt(text)
            else:
                prompt = self._create_english_prompt(text)
            
            response = self.model.generate_content(prompt)
            
            if response and response.text:
                summary_text = response.text.strip()
                word_count_original = len(text.split())
                word_count_summary = len(summary_text.split())
                
                return {
                    'success': True,
                    'summary': summary_text,
                    'language': language,
                    'word_count_original': word_count_original,
                    'word_count_summary': word_count_summary
                }
            else:
                return {
                    'success': False,
                    'error': 'No response generated from Gemini',
                    'summary': None
                }
                
        except Exception as e:
            error_msg = str(e)
            if "API_KEY_INVALID" in error_msg or "invalid api key" in error_msg.lower():
                return {
                    'success': False,
                    'error': 'Invalid API key. Please update your API key.',
                    'summary': None,
                    'needs_api_key': True
                }
            elif "quota" in error_msg.lower() or "limit" in error_msg.lower():
                return {
                    'success': False,
                    'error': 'API quota exceeded. Please try again later.',
                    'summary': None
                }
            
            return {
                'success': False,
                'error': f'Gemini API error: {error_msg}',
                'summary': None
            }

    def _create_kazakh_prompt(self, text: str) -> str:
        return f"""
Мынау қазақ тілінде сөйлескен немесе интервью мәтіні. Сіздің міндетіңіз осы мәтінді қысқаша және нақты түрде қорытындылау.

Қорытындыда мыналар болуы керек:
1. Негізгі тақырып немесе мәселе
2. Маңызды нүктелер және фактілер (3-5 пункт)
3. Қорытынды немесе шешім (егер бар болса)

Мәтін:
{text}

Қорытындыны қазақ тілінде жазыңыз, нақты және түсінікті болуы керек:
"""

    def _create_russian_prompt(self, text: str) -> str:
        return f"""
Это текст разговора или интервью на казахском/русском языке. Ваша задача - кратко и точно резюмировать этот текст.

Резюме должно содержать:
1. Основную тему или проблему
2. Ключевые моменты и факты (3-5 пунктов)
3. Выводы или решения (если есть)

Текст:
{text}

Напишите резюме на русском языке, кратко и понятно:
"""

    def _create_english_prompt(self, text: str) -> str:
        return f"""
This is a transcript of a conversation or interview in Kazakh/Russian language. Your task is to create a concise and accurate summary.

The summary should include:
1. Main topic or issue discussed
2. Key points and facts (3-5 bullet points)
3. Conclusions or solutions (if any)

Text:
{text}

Please write the summary in English, keep it concise and clear:
"""

    def get_model_info(self) -> Dict[str, Any]:
        return {
            'available': self.is_available(),
            'model_name': 'gemini-2.0-flash-exp' if self.model else None,
            'api_key_configured': bool(self.api_key),
            'config_file': self.config_path,
            'config_exists': os.path.exists(self.config_path),
            'supported_languages': ['kk', 'ru', 'en']
        }