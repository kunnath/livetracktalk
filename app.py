import streamlit as st
import speech_recognition as sr
import threading
import queue
import time
import re
from collections import Counter, defaultdict
import math
try:
    from deep_translator import GoogleTranslator
    translator = GoogleTranslator(source='auto', target='en')
except ImportError:
    st.error("Please install deep-translator: pip install deep-translator")
    st.stop()

try:
    from langdetect import detect, detect_langs, LangDetectException
except ImportError:
    st.error("Please install langdetect: pip install langdetect")
    st.stop()

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime
import numpy as np

# Initialize components
recognizer = sr.Recognizer()

class AudioQualityAnalyzer:
    """Analyzes audio quality, noise levels, and clarity metrics"""
    
    def __init__(self):
        self.quality_history = []
        self.noise_levels = []
        self.clarity_scores = []
        
    def analyze_audio_quality(self, audio_data, recognition_confidence, text_length):
        """Analyze audio quality based on multiple factors"""
        
        # Extract audio features
        audio_features = self._extract_audio_features(audio_data)
        
        # Calculate clarity score based on recognition success
        clarity_score = self._calculate_clarity_score(recognition_confidence, text_length, audio_features)
        
        # Estimate noise level
        noise_level = self._estimate_noise_level(audio_features)
        
        # Calculate signal quality
        signal_quality = self._calculate_signal_quality(audio_features, clarity_score)
        
        quality_metrics = {
            'timestamp': datetime.now(),
            'clarity_score': clarity_score,
            'noise_level': noise_level,
            'signal_quality': signal_quality,
            'recognition_confidence': recognition_confidence,
            'text_length': text_length,
            'audio_features': audio_features
        }
        
        # Store in history
        self.quality_history.append(quality_metrics)
        self.noise_levels.append(noise_level)
        self.clarity_scores.append(clarity_score)
        
        return quality_metrics
    
    def _extract_audio_features(self, audio_data):
        """Extract basic audio features from the audio data"""
        try:
            # Convert audio data to numpy array if possible
            if hasattr(audio_data, 'frame_data'):
                # Convert frame data to numpy array
                audio_array = np.frombuffer(audio_data.frame_data, dtype=np.int16)
                
                # Calculate basic audio metrics
                rms_level = np.sqrt(np.mean(audio_array.astype(float) ** 2))
                peak_level = np.max(np.abs(audio_array))
                zero_crossing_rate = np.sum(np.diff(np.sign(audio_array)) != 0) / len(audio_array)
                
                # Normalize values
                rms_normalized = min(rms_level / 32767.0, 1.0)  # 16-bit audio max
                peak_normalized = peak_level / 32767.0
                
                return {
                    'rms_level': rms_normalized,
                    'peak_level': peak_normalized,
                    'zero_crossing_rate': zero_crossing_rate,
                    'dynamic_range': peak_normalized - rms_normalized,
                    'audio_length': len(audio_array)
                }
            else:
                # Fallback for when detailed audio analysis isn't available
                return {
                    'rms_level': 0.5,  # Default moderate level
                    'peak_level': 0.7,
                    'zero_crossing_rate': 0.1,
                    'dynamic_range': 0.2,
                    'audio_length': 1000
                }
        except Exception as e:
            # Fallback with estimated values
            return {
                'rms_level': 0.4,
                'peak_level': 0.6,
                'zero_crossing_rate': 0.1,
                'dynamic_range': 0.2,
                'audio_length': 1000
            }
    
    def _calculate_clarity_score(self, recognition_confidence, text_length, audio_features):
        """Calculate overall clarity score (0-1)"""
        
        # Base score from recognition confidence
        base_score = recognition_confidence
        
        # Bonus for longer, more complete text
        length_bonus = min(text_length / 50.0, 0.2)  # Up to 20% bonus for longer text
        
        # Audio quality factors
        rms_factor = min(audio_features['rms_level'] * 2, 1.0)  # Prefer moderate RMS levels
        dynamic_range_factor = min(audio_features['dynamic_range'] * 3, 0.15)  # Good dynamic range helps
        
        # Penalty for very low or very high levels (likely noise or clipping)
        level_penalty = 0
        if audio_features['rms_level'] < 0.1 or audio_features['rms_level'] > 0.9:
            level_penalty = 0.1
        
        clarity_score = base_score + length_bonus + dynamic_range_factor - level_penalty
        return max(0, min(clarity_score, 1.0))
    
    def _estimate_noise_level(self, audio_features):
        """Estimate noise level (0-1, where 1 is very noisy)"""
        
        # High zero crossing rate often indicates noise
        zcr_noise = min(audio_features['zero_crossing_rate'] * 5, 0.4)
        
        # Very low RMS might indicate background noise only
        low_signal_noise = max(0, 0.3 - audio_features['rms_level']) if audio_features['rms_level'] < 0.3 else 0
        
        # Very high RMS might indicate clipping/distortion
        clipping_noise = max(0, audio_features['rms_level'] - 0.8) if audio_features['rms_level'] > 0.8 else 0
        
        # Poor dynamic range might indicate compression/noise
        dynamic_noise = max(0, 0.1 - audio_features['dynamic_range']) if audio_features['dynamic_range'] < 0.1 else 0
        
        total_noise = zcr_noise + low_signal_noise + clipping_noise + dynamic_noise
        return min(total_noise, 1.0)
    
    def _calculate_signal_quality(self, audio_features, clarity_score):
        """Calculate overall signal quality (0-1)"""
        
        # Optimal RMS level is around 0.3-0.7
        optimal_rms = 1.0 - abs(audio_features['rms_level'] - 0.5) * 2
        
        # Good dynamic range indicates clear audio
        dynamic_quality = min(audio_features['dynamic_range'] * 5, 1.0)
        
        # Low zero crossing rate is generally better for speech
        zcr_quality = max(0, 1.0 - audio_features['zero_crossing_rate'] * 3)
        
        # Combine with clarity score
        signal_quality = (optimal_rms * 0.3 + dynamic_quality * 0.3 + zcr_quality * 0.2 + clarity_score * 0.2)
        
        return max(0, min(signal_quality, 1.0))
    
    def get_quality_statistics(self):
        """Get overall quality statistics"""
        if not self.quality_history:
            return {}
        
        recent_history = self.quality_history[-20:]  # Last 20 measurements
        
        avg_clarity = np.mean([q['clarity_score'] for q in recent_history])
        avg_noise = np.mean([q['noise_level'] for q in recent_history])
        avg_signal_quality = np.mean([q['signal_quality'] for q in recent_history])
        
        quality_trend = self._calculate_trend([q['clarity_score'] for q in recent_history[-10:]])
        
        return {
            'average_clarity': avg_clarity,
            'average_noise_level': avg_noise,
            'average_signal_quality': avg_signal_quality,
            'quality_trend': quality_trend,
            'total_samples': len(self.quality_history),
            'quality_grade': self._get_quality_grade(avg_clarity, avg_noise, avg_signal_quality)
        }
    
    def _calculate_trend(self, values):
        """Calculate if quality is improving, declining, or stable"""
        if len(values) < 3:
            return "insufficient_data"
        
        # Simple linear trend
        x = np.arange(len(values))
        slope = np.polyfit(x, values, 1)[0]
        
        if slope > 0.02:
            return "improving"
        elif slope < -0.02:
            return "declining"
        else:
            return "stable"
    
    def _get_quality_grade(self, clarity, noise, signal_quality):
        """Get an overall quality grade"""
        overall_score = (clarity * 0.4 + (1 - noise) * 0.3 + signal_quality * 0.3)
        
        if overall_score >= 0.8:
            return "Excellent"
        elif overall_score >= 0.6:
            return "Good"
        elif overall_score >= 0.4:
            return "Fair"
        elif overall_score >= 0.2:
            return "Poor"
        else:
            return "Very Poor"
    
    def get_recommendations(self):
        """Get recommendations for improving audio quality"""
        if not self.quality_history:
            return []
        
        recent = self.quality_history[-5:]  # Last 5 samples
        recommendations = []
        
        avg_noise = np.mean([q['noise_level'] for q in recent])
        avg_clarity = np.mean([q['clarity_score'] for q in recent])
        avg_rms = np.mean([q['audio_features']['rms_level'] for q in recent])
        
        if avg_noise > 0.6:
            recommendations.append("🔇 High noise detected - try moving to a quieter location")
        
        if avg_clarity < 0.4:
            recommendations.append("📢 Low clarity - speak more clearly and closer to microphone")
        
        if avg_rms < 0.2:
            recommendations.append("🔊 Audio level too low - speak louder or adjust microphone gain")
        
        if avg_rms > 0.8:
            recommendations.append("🔉 Audio level too high - speak softer or reduce microphone gain")
        
        quality_stats = self.get_quality_statistics()
        if quality_stats.get('quality_trend') == 'declining':
            recommendations.append("📉 Audio quality declining - check microphone connection")
        
        if not recommendations:
            recommendations.append("✅ Audio quality is good - keep it up!")
        
        return recommendations

class EnhancedLanguageDetector:
    """Advanced language detection using multiple methods and patterns"""
    
    def __init__(self):
        # Language-specific patterns and characteristics
        self.language_patterns = {
            'en': {
                'common_words': ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'],
                'sounds': ['th', 'ing', 'tion', 'ly', 'ed'],
                'vowel_patterns': ['ee', 'oo', 'ou', 'ai', 'ay'],
                'typical_endings': ['ing', 'ed', 'ly', 'tion', 'sion']
            },
            'es': {
                'common_words': ['el', 'la', 'de', 'que', 'y', 'en', 'un', 'es', 'se', 'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son', 'con', 'para'],
                'sounds': ['ñ', 'rr', 'll', 'ch', 'ción'],
                'vowel_patterns': ['ia', 'ie', 'io', 'ua', 'ue', 'uo'],
                'typical_endings': ['ción', 'sión', 'ando', 'endo', 'mente']
            },
            'fr': {
                'common_words': ['le', 'de', 'et', 'à', 'un', 'il', 'être', 'et', 'en', 'avoir', 'que', 'pour', 'dans', 'ce', 'son', 'une', 'sur', 'avec', 'ne', 'se'],
                'sounds': ['eau', 'eux', 'oux', 'eur', 'tion'],
                'vowel_patterns': ['eau', 'eux', 'oux', 'eur', 'ien', 'ion'],
                'typical_endings': ['tion', 'sion', 'ment', 'eux', 'eur']
            },
            'de': {
                'common_words': ['der', 'die', 'und', 'in', 'den', 'von', 'zu', 'das', 'mit', 'sich', 'des', 'auf', 'für', 'ist', 'im', 'dem', 'nicht', 'ein', 'eine', 
                               'haben', 'werden', 'können', 'sein', 'ich', 'sie', 'er', 'wir', 'ihr', 'aber', 'oder', 'auch', 'nur', 'noch', 'wie', 'was', 'wo', 'wenn', 'dann'],
                'sounds': ['sch', 'ch', 'tz', 'pf', 'ung', 'tsch', 'ck', 'ph', 'th'],
                'vowel_patterns': ['ie', 'ei', 'au', 'eu', 'äu', 'ü', 'ö', 'ä', 'ue', 'oe', 'ae'],
                'typical_endings': ['ung', 'keit', 'heit', 'lich', 'isch', 'tion', 'ern', 'est', 'end', 'elt', 'ert']
            },
            'it': {
                'common_words': ['il', 'di', 'che', 'e', 'la', 'per', 'un', 'in', 'con', 'del', 'da', 'a', 'al', 'le', 'si', 'gli', 'una', 'lo', 'su', 'dei'],
                'sounds': ['gli', 'gn', 'sc', 'zione', 'zio'],
                'vowel_patterns': ['ia', 'ie', 'io', 'uo', 'ue', 'ua'],
                'typical_endings': ['zione', 'mente', 'oso', 'osa', 'are', 'ere', 'ire']
            },
            'pt': {
                'common_words': ['o', 'de', 'a', 'e', 'do', 'da', 'em', 'um', 'para', 'com', 'não', 'uma', 'os', 'no', 'se', 'na', 'por', 'mais', 'as', 'dos'],
                'sounds': ['ão', 'nh', 'lh', 'ção', 'são'],
                'vowel_patterns': ['ão', 'ãe', 'õe', 'iu', 'ou', 'ai', 'ei', 'oi'],
                'typical_endings': ['ção', 'são', 'mente', 'oso', 'osa', 'ade']
            },
            'ru': {
                'common_words': ['и', 'в', 'не', 'на', 'я', 'быть', 'тот', 'он', 'с', 'а', 'как', 'по', 'это', 'она', 'к', 'но', 'мы', 'что', 'за', 'из'],
                'sounds': ['ть', 'сь', 'нь', 'ся', 'ия'],
                'vowel_patterns': ['ие', 'ия', 'ою', 'ею', 'ую', 'ая', 'ее', 'ии'],
                'typical_endings': ['ость', 'ение', 'ание', 'ский', 'ская', 'ское']
            },
            'zh-cn': {
                'common_words': ['的', '是', '了', '在', '我', '有', '和', '就', '不', '人', '都', '一', '个', '来', '到', '时', '大', '地', '为', '上'],
                'sounds': ['zh', 'ch', 'sh', 'ng', 'ian', 'iang', 'iong', 'uang'],
                'vowel_patterns': ['ai', 'ei', 'ao', 'ou', 'an', 'en', 'ang', 'eng', 'ong'],
                'typical_endings': ['ing', 'ang', 'ong', 'ung']
            },
            'ja': {
                'common_words': ['の', 'に', 'は', 'を', 'た', 'が', 'で', 'て', 'と', 'し', 'れ', 'さ', 'ある', 'いる', 'する', 'です', 'ます', 'だ', 'である'],
                'sounds': ['です', 'ます', 'した', 'って', 'tion'],
                'vowel_patterns': ['ai', 'ei', 'oi', 'ui', 'au', 'eu', 'iu', 'ou'],
                'typical_endings': ['です', 'ます', 'した', 'って', 'から', 'まで']
            },
            'ko': {
                'common_words': ['이', '가', '은', '는', '을', '를', '의', '에', '와', '과', '로', '으로', '에서', '까지', '부터', '하다', '있다', '없다', '되다'],
                'sounds': ['습니다', '입니다', '했습니다', '겠습니다'],
                'vowel_patterns': ['아', '어', '오', '우', '으', '이', '애', '에', '외', '위'],
                'typical_endings': ['습니다', '입니다', '했습니다', '겠습니다', '세요', '해요']
            },
            'ar': {
                'common_words': ['في', 'من', 'إلى', 'على', 'هذا', 'هذه', 'التي', 'الذي', 'كان', 'كانت', 'يكون', 'تكون', 'هو', 'هي', 'أن', 'أو', 'لا', 'نعم'],
                'sounds': ['ال', 'ين', 'ون', 'ات', 'ية'],
                'vowel_patterns': ['اء', 'ای', 'او', 'ای', 'یا', 'وا'],
                'typical_endings': ['ية', 'ين', 'ون', 'ات', 'ها', 'هم', 'هن']
            },
            'hi': {
                'common_words': ['है', 'में', 'के', 'की', 'को', 'से', 'पर', 'और', 'या', 'यह', 'वह', 'एक', 'दो', 'तीन', 'कि', 'जो', 'कौन', 'क्या', 'कैसे'],
                'sounds': ['ing', 'tion', 'sion', 'ment'],
                'vowel_patterns': ['ाई', 'ाऊ', 'ेई', 'ोऊ', 'ाए', 'ाओ'],
                'typical_endings': ['ता', 'ती', 'ते', 'ना', 'नी', 'ने', 'गा', 'गी', 'गे']
            }
        }
        
        # Confidence weights for different detection methods
        self.method_weights = {
            'langdetect': 0.4,
            'pattern_matching': 0.3,
            'google_translate': 0.2,
            'character_analysis': 0.1
        }
    
    def detect_language_enhanced(self, text, audio_features=None):
        """Enhanced language detection using multiple methods"""
        if not text.strip():
            return 'unknown', 0.0
        
        detection_results = {}
        
        # Method 1: langdetect library with probabilities
        try:
            lang_probs = detect_langs(text)
            if lang_probs:
                best_lang = lang_probs[0]
                detection_results['langdetect'] = {
                    'language': best_lang.lang,
                    'confidence': best_lang.prob
                }
        except LangDetectException:
            pass
        
        # Method 2: Pattern matching based on language characteristics
        pattern_result = self._pattern_based_detection(text)
        if pattern_result:
            detection_results['pattern_matching'] = pattern_result
        
        # Method 3: Character-based analysis
        char_result = self._character_based_detection(text)
        if char_result:
            detection_results['character_analysis'] = char_result
        
        # Method 4: Google Translate detection (as fallback)
        try:
            from deep_translator import GoogleTranslator
            detected = GoogleTranslator(source='auto', target='en').translate(text[:100])  # Use first 100 chars
            # This is indirect - we'll use pattern matching as primary
        except:
            pass
        
        # Combine results using weighted scoring
        return self._combine_detection_results(detection_results, text)
    
    def _pattern_based_detection(self, text):
        """Detect language based on characteristic patterns"""
        text_lower = text.lower()
        scores = {}
        
        for lang, patterns in self.language_patterns.items():
            score = 0
            total_checks = 0
            
            # Check common words
            words = text_lower.split()
            common_word_hits = sum(1 for word in words if word in patterns['common_words'])
            if words:
                score += (common_word_hits / len(words)) * 0.4
                total_checks += 0.4
            
            # Check characteristic sounds/patterns
            sound_hits = sum(1 for sound in patterns['sounds'] if sound in text_lower)
            if patterns['sounds']:
                score += (sound_hits / len(patterns['sounds'])) * 0.3
                total_checks += 0.3
            
            # Check vowel patterns
            vowel_hits = sum(1 for pattern in patterns['vowel_patterns'] if pattern in text_lower)
            if patterns['vowel_patterns']:
                score += (vowel_hits / len(patterns['vowel_patterns'])) * 0.2
                total_checks += 0.2
            
            # Check typical endings
            ending_hits = sum(1 for ending in patterns['typical_endings'] 
                            if any(word.endswith(ending) for word in words))
            if patterns['typical_endings']:
                score += (ending_hits / len(patterns['typical_endings'])) * 0.1
                total_checks += 0.1
            
            if total_checks > 0:
                scores[lang] = score / total_checks
        
        if scores:
            best_lang = max(scores.items(), key=lambda x: x[1])
            return {
                'language': best_lang[0],
                'confidence': best_lang[1]
            }
        return None
    
    def _character_based_detection(self, text):
        """Detect language based on character sets and Unicode ranges"""
        char_scores = {}
        
        # Character set analysis
        total_chars = len(text)
        if total_chars == 0:
            return None
        
        # Count different character types
        latin_chars = sum(1 for c in text if ord(c) < 256)
        cyrillic_chars = sum(1 for c in text if 0x0400 <= ord(c) <= 0x04FF)
        chinese_chars = sum(1 for c in text if 0x4E00 <= ord(c) <= 0x9FFF)
        arabic_chars = sum(1 for c in text if 0x0600 <= ord(c) <= 0x06FF)
        devanagari_chars = sum(1 for c in text if 0x0900 <= ord(c) <= 0x097F)
        korean_chars = sum(1 for c in text if 0xAC00 <= ord(c) <= 0xD7AF)
        japanese_hiragana = sum(1 for c in text if 0x3040 <= ord(c) <= 0x309F)
        japanese_katakana = sum(1 for c in text if 0x30A0 <= ord(c) <= 0x30FF)
        
        # Score based on character distribution
        if cyrillic_chars / total_chars > 0.3:
            char_scores['ru'] = cyrillic_chars / total_chars
        if chinese_chars / total_chars > 0.3:
            char_scores['zh-cn'] = chinese_chars / total_chars
        if arabic_chars / total_chars > 0.3:
            char_scores['ar'] = arabic_chars / total_chars
        if devanagari_chars / total_chars > 0.3:
            char_scores['hi'] = devanagari_chars / total_chars
        if korean_chars / total_chars > 0.3:
            char_scores['ko'] = korean_chars / total_chars
        if (japanese_hiragana + japanese_katakana) / total_chars > 0.2:
            char_scores['ja'] = (japanese_hiragana + japanese_katakana) / total_chars
        
        if char_scores:
            best_lang = max(char_scores.items(), key=lambda x: x[1])
            return {
                'language': best_lang[0],
                'confidence': best_lang[1]
            }
        
        # If mostly Latin characters, could be European languages
        if latin_chars / total_chars > 0.8:
            return {
                'language': 'en',  # Default to English for Latin scripts
                'confidence': 0.5
            }
        
        return None
    
    def _combine_detection_results(self, results, text):
        """Combine multiple detection results using weighted scoring"""
        if not results:
            return 'unknown', 0.0
        
        language_scores = defaultdict(float)
        total_weight = 0
        
        for method, result in results.items():
            if method in self.method_weights and result:
                weight = self.method_weights[method]
                lang = result['language']
                confidence = result['confidence']
                
                language_scores[lang] += weight * confidence
                total_weight += weight
        
        if not language_scores:
            return 'unknown', 0.0
        
        # Get the best scoring language
        best_lang = max(language_scores.items(), key=lambda x: x[1])
        final_confidence = best_lang[1] / total_weight if total_weight > 0 else 0.0
        
        # Apply minimum confidence threshold
        if final_confidence < 0.3:
            return 'unknown', final_confidence
        
        return best_lang[0], final_confidence
    
    def get_language_details(self, detected_lang, confidence, text):
        """Get detailed information about the detected language"""
        details = {
            'detected_language': detected_lang,
            'confidence': confidence,
            'confidence_level': self._get_confidence_level(confidence),
            'text_length': len(text),
            'word_count': len(text.split()),
        }
        
        # Add language-specific characteristics found
        if detected_lang in self.language_patterns:
            patterns = self.language_patterns[detected_lang]
            text_lower = text.lower()
            
            details['characteristics_found'] = {
                'common_words': [word for word in text_lower.split() if word in patterns['common_words']],
                'sounds_detected': [sound for sound in patterns['sounds'] if sound in text_lower],
                'typical_patterns': [pattern for pattern in patterns['vowel_patterns'] if pattern in text_lower]
            }
        
        return details
    
    def _get_confidence_level(self, confidence):
        """Convert numerical confidence to descriptive level"""
        if confidence >= 0.8:
            return "Very High"
        elif confidence >= 0.6:
            return "High"
        elif confidence >= 0.4:
            return "Medium"
        elif confidence >= 0.2:
            return "Low"
        else:
            return "Very Low"

class KeywordAnalyzer:
    """Analyzes speech for specific keywords and patterns"""
    
    def __init__(self):
        self.keyword_matches = defaultdict(list)
        self.sound_patterns = {}
        
    def add_keywords(self, keywords):
        """Add keywords to track (case-insensitive)"""
        self.keywords = [kw.lower().strip() for kw in keywords if kw.strip()]
        
    def add_sound_patterns(self, patterns):
        """Add sound patterns to detect (e.g., laughter, applause)"""
        self.sound_patterns = {pattern.lower(): 0 for pattern in patterns if pattern.strip()}
        
    def analyze_text(self, text, timestamp, language):
        """Analyze text for keywords and patterns"""
        if not hasattr(self, 'keywords'):
            return {}
            
        text_lower = text.lower()
        matches = {}
        
        # Check for exact keyword matches
        for keyword in self.keywords:
            if keyword in text_lower:
                # Count occurrences
                count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                if count > 0:
                    matches[keyword] = count
                    self.keyword_matches[keyword].append({
                        'timestamp': timestamp,
                        'text': text,
                        'language': language,
                        'count': count
                    })
        
        return matches
    
    def get_keyword_stats(self):
        """Get statistics about keyword occurrences"""
        stats = {}
        for keyword, occurrences in self.keyword_matches.items():
            stats[keyword] = {
                'total_count': sum(occ['count'] for occ in occurrences),
                'total_mentions': len(occurrences),
                'languages': list(set(occ['language'] for occ in occurrences)),
                'latest_mention': max(occ['timestamp'] for occ in occurrences) if occurrences else None
            }
        return stats
    
    def get_keyword_timeline(self):
        """Get timeline data for keyword visualization"""
        timeline_data = []
        for keyword, occurrences in self.keyword_matches.items():
            for occ in occurrences:
                timeline_data.append({
                    'keyword': keyword,
                    'timestamp': occ['timestamp'],
                    'count': occ['count'],
                    'language': occ['language'],
                    'text': occ['text'][:100] + '...' if len(occ['text']) > 100 else occ['text']
                })
        return timeline_data

# Enhanced language code mapping for better display
LANGUAGE_NAMES = {
    'af': 'Afrikaans', 'ar': 'Arabic', 'bg': 'Bulgarian', 'bn': 'Bengali',
    'ca': 'Catalan', 'cs': 'Czech', 'cy': 'Welsh', 'da': 'Danish',
    'de': 'German', 'el': 'Greek', 'en': 'English', 'es': 'Spanish',
    'et': 'Estonian', 'fa': 'Persian', 'fi': 'Finnish', 'fr': 'French',
    'gu': 'Gujarati', 'he': 'Hebrew', 'hi': 'Hindi', 'hr': 'Croatian',
    'hu': 'Hungarian', 'id': 'Indonesian', 'it': 'Italian', 'ja': 'Japanese',
    'kn': 'Kannada', 'ko': 'Korean', 'lt': 'Lithuanian', 'lv': 'Latvian',
    'mk': 'Macedonian', 'ml': 'Malayalam', 'mr': 'Marathi', 'ne': 'Nepali',
    'nl': 'Dutch', 'no': 'Norwegian', 'pa': 'Punjabi', 'pl': 'Polish',
    'pt': 'Portuguese', 'ro': 'Romanian', 'ru': 'Russian', 'sk': 'Slovak',
    'sl': 'Slovenian', 'so': 'Somali', 'sq': 'Albanian', 'sv': 'Swedish',
    'sw': 'Swahili', 'ta': 'Tamil', 'te': 'Telugu', 'th': 'Thai',
    'tl': 'Filipino', 'tr': 'Turkish', 'uk': 'Ukrainian', 'ur': 'Urdu',
    'vi': 'Vietnamese', 'zh-cn': 'Chinese (Simplified)', 'zh-tw': 'Chinese (Traditional)',
    'zh': 'Chinese', 'unknown': 'Unknown Language'
}

class RealTimeSpeechProcessor:
    def __init__(self):
        self.is_listening = False
        self.audio_queue = queue.Queue()
        self.result_queue = queue.Queue()
        self.microphone = sr.Microphone()
        self.keyword_analyzer = KeywordAnalyzer()
        self.language_detector = EnhancedLanguageDetector()
        self.audio_quality_analyzer = AudioQualityAnalyzer()
        
        # Adjust for ambient noise
        with self.microphone as source:
            recognizer.adjust_for_ambient_noise(source)
    
    def set_keywords(self, keywords):
        """Set keywords to track during speech recognition"""
        self.keyword_analyzer.add_keywords(keywords)
    
    def listen_continuously(self):
        """Continuously listen for audio input"""
        def callback(recognizer, audio):
            try:
                self.audio_queue.put_nowait(audio)
            except queue.Full:
                pass
        
        self.stop_listening = recognizer.listen_in_background(
            self.microphone, callback, phrase_time_limit=3
        )
    
    def process_audio(self):
        """Process audio from the queue"""
        while self.is_listening:
            try:
                audio = self.audio_queue.get(timeout=1)
                try:
                    # Convert speech to text with multi-language support
                    text = None
                    recognition_language = None
                    
                    # Try auto-detection first (most efficient)
                    try:
                        text = recognizer.recognize_google(audio)
                        recognition_language = "auto-detect"
                    except sr.UnknownValueError:
                        # Auto-detection failed, try specific languages
                        # Focus on most common languages for better German support
                        fallback_languages = [
                            'de-DE',   # German (prioritized for user's request)
                            'en-US',   # English
                            'es-ES',   # Spanish
                            'fr-FR',   # French
                            'it-IT',   # Italian
                        ]
                        
                        for lang_code in fallback_languages:
                            try:
                                text = recognizer.recognize_google(audio, language=lang_code)
                                recognition_language = lang_code
                                if text and text.strip():
                                    break
                            except (sr.UnknownValueError, sr.RequestError):
                                continue
                    
                    if text and text.strip():
                        # Enhanced language detection
                        detected_lang, lang_confidence = self.language_detector.detect_language_enhanced(text)
                        language_details = self.language_detector.get_language_details(detected_lang, lang_confidence, text)
                        
                        # Audio quality analysis
                        audio_quality = self.audio_quality_analyzer.analyze_audio_quality(
                            audio, lang_confidence, len(text)
                        )
                        
                        # Translate to English if not already English
                        translated_text = ""
                        if detected_lang != 'en' and detected_lang != 'unknown':
                            try:
                                translated_text = translator.translate(text)
                            except Exception as e:
                                translated_text = f"Translation error: {str(e)}"
                        else:
                            translated_text = text if detected_lang == 'en' else "Could not translate"
                        
                        # Analyze for keywords
                        timestamp = datetime.now()
                        language_name = LANGUAGE_NAMES.get(detected_lang, detected_lang.title())
                        keyword_matches = self.keyword_analyzer.analyze_text(text, timestamp, language_name)
                        
                        # Put result in queue with enhanced language and audio quality information
                        result = {
                            'timestamp': timestamp,
                            'original_text': text,
                            'detected_language': detected_lang,
                            'language_name': language_name,
                            'confidence': lang_confidence,
                            'confidence_level': language_details['confidence_level'],
                            'language_details': language_details,
                            'translated_text': translated_text,
                            'keyword_matches': keyword_matches,
                            'audio_quality': audio_quality,
                            'recognition_language': recognition_language
                        }
                        self.result_queue.put_nowait(result)
                        
                except sr.UnknownValueError:
                    pass  # Could not understand audio
                except sr.RequestError as e:
                    st.error(f"Could not request results; {e}")
                    
            except queue.Empty:
                pass
            except Exception as e:
                st.error(f"Error processing audio: {e}")
    
    def start_listening(self):
        """Start the listening process"""
        self.is_listening = True
        self.listen_continuously()
        
        # Start processing thread
        self.processing_thread = threading.Thread(target=self.process_audio)
        self.processing_thread.daemon = True
        self.processing_thread.start()
    
    def stop_listening_process(self):
        """Stop the listening process"""
        self.is_listening = False
        if hasattr(self, 'stop_listening'):
            self.stop_listening()

def create_language_chart(language_data):
    """Create a pie chart showing language distribution"""
    if not language_data:
        return go.Figure()
    
    df = pd.DataFrame(list(language_data.items()), columns=['Language', 'Count'])
    fig = px.pie(df, values='Count', names='Language', title='Detected Languages Distribution')
    return fig

def create_timeline_chart(results):
    """Create a timeline chart of detected languages"""
    if not results:
        return go.Figure()
    
    df = pd.DataFrame(results)
    fig = px.scatter(df, x='timestamp', y='language_name', 
                    color='language_name', size='confidence',
                    title='Language Detection Timeline',
                    hover_data=['original_text', 'translated_text'])
    return fig

def create_keyword_frequency_chart(keyword_stats):
    """Create a bar chart showing keyword frequencies"""
    if not keyword_stats:
        return go.Figure()
    
    keywords = list(keyword_stats.keys())
    counts = [stats['total_count'] for stats in keyword_stats.values()]
    mentions = [stats['total_mentions'] for stats in keyword_stats.values()]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name='Total Occurrences',
        x=keywords,
        y=counts,
        text=counts,
        textposition='auto',
    ))
    fig.add_trace(go.Bar(
        name='Total Mentions',
        x=keywords,
        y=mentions,
        text=mentions,
        textposition='auto',
    ))
    
    fig.update_layout(
        title='Keyword Frequency Analysis',
        xaxis_title='Keywords',
        yaxis_title='Count',
        barmode='group'
    )
    return fig

def create_keyword_timeline_chart(timeline_data):
    """Create a timeline chart for keyword occurrences"""
    if not timeline_data:
        return go.Figure()
    
    df = pd.DataFrame(timeline_data)
    fig = px.scatter(df, x='timestamp', y='keyword', 
                    color='keyword', size='count',
                    title='Keyword Detection Timeline',
                    hover_data=['text', 'language', 'count'])
    fig.update_layout(yaxis={'categoryorder': 'total ascending'})
    return fig

def create_keyword_language_heatmap(keyword_stats):
    """Create a heatmap showing keyword distribution across languages"""
    if not keyword_stats:
        return go.Figure()
    
    # Prepare data for heatmap
    all_languages = set()
    for stats in keyword_stats.values():
        all_languages.update(stats['languages'])
    
    if not all_languages:
        return go.Figure()
    
    all_languages = sorted(list(all_languages))
    keywords = list(keyword_stats.keys())
    
    heatmap_data = []
    for keyword in keywords:
        row = []
        for language in all_languages:
            count = keyword_stats[keyword]['total_count'] if language in keyword_stats[keyword]['languages'] else 0
            row.append(count)
        heatmap_data.append(row)
    
    fig = go.Figure(data=go.Heatmap(
        z=heatmap_data,
        x=all_languages,
        y=keywords,
        colorscale='Viridis',
        text=heatmap_data,
        texttemplate="%{text}",
        textfont={"size": 10},
    ))
    
    fig.update_layout(
        title='Keyword Distribution Across Languages',
        xaxis_title='Languages',
        yaxis_title='Keywords'
    )
    return fig

def create_language_confidence_chart(results):
    """Create a chart showing language detection confidence over time"""
    if not results:
        return go.Figure()
    
    df = pd.DataFrame(results)
    
    # Create confidence level mapping
    confidence_colors = {
        'Very High': '#2E8B57',  # Sea Green
        'High': '#32CD32',       # Lime Green
        'Medium': '#FFD700',     # Gold
        'Low': '#FF8C00',        # Dark Orange
        'Very Low': '#DC143C'    # Crimson
    }
    
    fig = px.scatter(df, x='timestamp', y='confidence', 
                    color='confidence_level', 
                    size='confidence',
                    hover_data=['language_name', 'original_text'],
                    color_discrete_map=confidence_colors,
                    title='Language Detection Confidence Over Time')
    
    fig.update_layout(
        xaxis_title='Time',
        yaxis_title='Confidence Score',
        yaxis=dict(range=[0, 1])
    )
    
    return fig

def create_language_detection_stats(results):
    """Create statistics about language detection accuracy"""
    if not results:
        return {}
    
    confidence_levels = [r.get('confidence_level', 'Unknown') for r in results]
    avg_confidence = np.mean([r['confidence'] for r in results if 'confidence' in r])
    
    stats = {
        'total_detections': len(results),
        'average_confidence': avg_confidence,
        'confidence_distribution': dict(Counter(confidence_levels)),
        'high_confidence_percentage': (confidence_levels.count('Very High') + confidence_levels.count('High')) / len(confidence_levels) * 100 if confidence_levels else 0
    }
    
    return stats

def create_audio_quality_chart(results):
    """Create a chart showing audio quality metrics over time"""
    if not results:
        return go.Figure()
    
    # Extract audio quality data
    quality_data = []
    for result in results:
        if 'audio_quality' in result:
            aq = result['audio_quality']
            quality_data.append({
                'timestamp': result['timestamp'],
                'clarity_score': aq['clarity_score'],
                'noise_level': aq['noise_level'],
                'signal_quality': aq['signal_quality'],
                'language_confidence': result['confidence']
            })
    
    if not quality_data:
        return go.Figure()
    
    df = pd.DataFrame(quality_data)
    
    fig = go.Figure()
    
    # Add clarity score
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['clarity_score'],
        mode='lines+markers',
        name='Clarity Score',
        line=dict(color='green', width=2),
        hovertemplate='<b>Clarity</b>: %{y:.3f}<br>Time: %{x}<extra></extra>'
    ))
    
    # Add noise level (inverted for better visualization)
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=1 - df['noise_level'],  # Invert so higher is better
        mode='lines+markers',
        name='Audio Quality (1-noise)',
        line=dict(color='blue', width=2),
        hovertemplate='<b>Audio Quality</b>: %{y:.3f}<br>Time: %{x}<extra></extra>'
    ))
    
    # Add signal quality
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['signal_quality'],
        mode='lines+markers',
        name='Signal Quality',
        line=dict(color='orange', width=2),
        hovertemplate='<b>Signal Quality</b>: %{y:.3f}<br>Time: %{x}<extra></extra>'
    ))
    
    # Add language confidence for comparison
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['language_confidence'],
        mode='lines+markers',
        name='Language Confidence',
        line=dict(color='red', width=1, dash='dash'),
        hovertemplate='<b>Lang Confidence</b>: %{y:.3f}<br>Time: %{x}<extra></extra>'
    ))
    
    fig.update_layout(
        title='Audio Quality & Language Detection Over Time',
        xaxis_title='Time',
        yaxis_title='Quality Score (0-1)',
        yaxis=dict(range=[0, 1]),
        hovermode='x unified',
        legend=dict(x=0, y=1)
    )
    
    return fig

def create_noise_vs_confidence_scatter(results):
    """Create scatter plot showing relationship between noise and confidence"""
    if not results:
        return go.Figure()
    
    # Extract data
    data_points = []
    for result in results:
        if 'audio_quality' in result:
            aq = result['audio_quality']
            data_points.append({
                'noise_level': aq['noise_level'],
                'language_confidence': result['confidence'],
                'clarity_score': aq['clarity_score'],
                'text': result['original_text'][:50] + '...' if len(result['original_text']) > 50 else result['original_text'],
                'timestamp': result['timestamp'].strftime('%H:%M:%S')
            })
    
    if not data_points:
        return go.Figure()
    
    df = pd.DataFrame(data_points)
    
    fig = px.scatter(
        df, 
        x='noise_level', 
        y='language_confidence',
        size='clarity_score',
        color='clarity_score',
        hover_data=['text', 'timestamp'],
        title='Language Detection vs Audio Quality',
        labels={
            'noise_level': 'Noise Level (0=clean, 1=noisy)',
            'language_confidence': 'Language Detection Confidence'
        },
        color_continuous_scale='RdYlGn'
    )
    
    fig.update_layout(
        xaxis=dict(range=[0, 1]),
        yaxis=dict(range=[0, 1])
    )
    
    return fig

def create_audio_quality_gauge(quality_stats):
    """Create gauge charts for current audio quality metrics"""
    if not quality_stats:
        return go.Figure()
    
    fig_clarity = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = quality_stats.get('average_clarity', 0),
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Audio Clarity"},
        delta = {'reference': 0.7},
        gauge = {
            'axis': {'range': [None, 1]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, 0.3], 'color': "lightgray"},
                {'range': [0.3, 0.7], 'color': "yellow"},
                {'range': [0.7, 1], 'color': "green"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 0.8
            }
        }
    ))
    
    return fig_clarity

def get_audio_quality_recommendations(processor):
    """Get audio quality recommendations"""
    if hasattr(processor, 'audio_quality_analyzer'):
        return processor.audio_quality_analyzer.get_recommendations()
    return []

def main():
    st.set_page_config(
        page_title="AutoTalk - Real-time Speech Translation",
        page_icon="🗣️",
        layout="wide"
    )
    
    st.title("🗣️ AutoTalk - Real-time Speech Identification & Translation")
    st.markdown("---")
    
    # Initialize session state
    if 'processor' not in st.session_state:
        st.session_state.processor = RealTimeSpeechProcessor()
    if 'results' not in st.session_state:
        st.session_state.results = []
    if 'is_listening' not in st.session_state:
        st.session_state.is_listening = False
    if 'language_stats' not in st.session_state:
        st.session_state.language_stats = {}
    if 'keywords' not in st.session_state:
        st.session_state.keywords = []
    if 'keyword_filter_enabled' not in st.session_state:
        st.session_state.keyword_filter_enabled = False
    
    # Sidebar controls
    with st.sidebar:
        st.header("Controls")
        
        # Start/Stop buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🎤 Start", type="primary", disabled=st.session_state.is_listening):
                st.session_state.is_listening = True
                st.session_state.processor.start_listening()
                st.success("Started listening...")
        
        with col2:
            if st.button("⏹️ Stop", disabled=not st.session_state.is_listening):
                st.session_state.is_listening = False
                st.session_state.processor.stop_listening_process()
                st.info("Stopped listening.")
        
        st.markdown("---")
        
        # Keyword Filtering Section
        st.header("🔍 Keyword Analysis")
        
        # Enable/disable keyword filtering
        st.session_state.keyword_filter_enabled = st.checkbox(
            "Enable Keyword Analysis", 
            value=st.session_state.keyword_filter_enabled
        )
        
        if st.session_state.keyword_filter_enabled:
            # Keyword input
            keyword_input = st.text_area(
                "Keywords to Track (one per line):",
                placeholder="Enter keywords to track:\nhello\nthank you\nyes\nno\nhelp",
                height=100
            )
            
            if st.button("📝 Update Keywords"):
                keywords = [kw.strip() for kw in keyword_input.split('\n') if kw.strip()]
                st.session_state.keywords = keywords
                st.session_state.processor.set_keywords(keywords)
                st.success(f"Updated {len(keywords)} keywords!")
            
            # Show current keywords
            if st.session_state.keywords:
                st.write("**Current Keywords:**")
                for i, keyword in enumerate(st.session_state.keywords, 1):
                    st.write(f"{i}. {keyword}")
            
            # Preset keyword categories
            st.write("**Quick Presets:**")
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("💼 Business"):
                    business_keywords = ["meeting", "project", "deadline", "budget", "client", "proposal", "contract", "revenue"]
                    st.session_state.keywords = business_keywords
                    st.session_state.processor.set_keywords(business_keywords)
                    st.success("Business keywords loaded!")
                
                if st.button("🎓 Education"):
                    education_keywords = ["student", "teacher", "homework", "exam", "grade", "study", "learn", "class"]
                    st.session_state.keywords = education_keywords
                    st.session_state.processor.set_keywords(education_keywords)
                    st.success("Education keywords loaded!")
            
            with col2:
                if st.button("� Emotions"):
                    emotion_keywords = ["happy", "sad", "angry", "excited", "worried", "love", "hate", "feel"]
                    st.session_state.keywords = emotion_keywords
                    st.session_state.processor.set_keywords(emotion_keywords)
                    st.success("Emotion keywords loaded!")
                
                if st.button("🏥 Medical"):
                    medical_keywords = ["doctor", "patient", "medicine", "pain", "symptoms", "treatment", "hospital", "health"]
                    st.session_state.keywords = medical_keywords
                    st.session_state.processor.set_keywords(medical_keywords)
                    st.success("Medical keywords loaded!")
        
        st.markdown("---")
        
        # Clear results
        if st.button("�🗑️ Clear Results"):
            st.session_state.results = []
            st.session_state.language_stats = {}
            # Reset keyword analyzer
            st.session_state.processor.keyword_analyzer = KeywordAnalyzer()
            if st.session_state.keywords:
                st.session_state.processor.set_keywords(st.session_state.keywords)
            st.success("Results cleared!")
        
        st.markdown("---")
        
        # German Language Test
        st.header("🇩🇪 German Test")
        if st.button("Test German Detection"):
            # Test German language detection with sample text
            test_text = "Guten Tag, wie geht es Ihnen heute?"
            detected_lang, confidence = st.session_state.processor.language_detector.detect_language_enhanced(test_text)
            language_name = LANGUAGE_NAMES.get(detected_lang, detected_lang.title())
            
            if detected_lang == 'de':
                st.success(f"✅ German detected correctly!")
                st.write(f"**Text:** {test_text}")
                st.write(f"**Detected:** {language_name} ({detected_lang})")
                st.write(f"**Confidence:** {confidence:.3f}")
            else:
                st.error(f"❌ German detection failed")
                st.write(f"**Text:** {test_text}")
                st.write(f"**Detected:** {language_name} ({detected_lang})")
                st.write(f"**Confidence:** {confidence:.3f}")
                st.info("Try speaking clearly in German or check your microphone settings.")
        
        st.markdown("---")
        
        # Language Detection Settings
        st.header("🎯 Detection Settings")
        
        if st.session_state.results:
            detection_stats = create_language_detection_stats(st.session_state.results)
            st.metric("Detection Accuracy", f"{detection_stats['average_confidence']:.3f}")
            st.metric("High Confidence", f"{detection_stats['high_confidence_percentage']:.1f}%")
            
            # Show confidence distribution
            if detection_stats['confidence_distribution']:
                st.write("**Confidence Levels:**")
                for level, count in detection_stats['confidence_distribution'].items():
                    st.write(f"• {level}: {count}")
        
        st.markdown("---")
        
        # Statistics
        st.header("📊 Statistics")
        st.metric("Total Detections", len(st.session_state.results))
        st.metric("Languages Detected", len(st.session_state.language_stats))
        
        if st.session_state.language_stats:
            most_common_lang = max(st.session_state.language_stats.items(), key=lambda x: x[1])
            st.metric("Most Common Language", most_common_lang[0])
        
        # Audio quality statistics
        audio_quality_results = [r for r in st.session_state.results if 'audio_quality' in r]
        if audio_quality_results:
            st.markdown("---")
            st.header("🎵 Audio Quality")
            
            avg_clarity = np.mean([r['audio_quality']['clarity_score'] for r in audio_quality_results])
            avg_noise = np.mean([r['audio_quality']['noise_level'] for r in audio_quality_results])
            
            clarity_color = "🟢" if avg_clarity >= 0.7 else "🟡" if avg_clarity >= 0.4 else "🔴"
            noise_color = "🟢" if avg_noise <= 0.3 else "🟡" if avg_noise <= 0.6 else "🔴"
            
            st.metric("Audio Clarity", f"{avg_clarity:.3f} {clarity_color}")
            st.metric("Noise Level", f"{avg_noise:.3f} {noise_color}")
            
            # Audio quality recommendations count
            recommendations = get_audio_quality_recommendations(st.session_state.processor)
            if recommendations:
                st.metric("Quality Tips", len(recommendations))
        
        # Keyword statistics
        if st.session_state.keyword_filter_enabled and st.session_state.keywords:
            keyword_stats = st.session_state.processor.keyword_analyzer.get_keyword_stats()
            total_keyword_hits = sum(stats['total_count'] for stats in keyword_stats.values())
            st.metric("Keyword Hits", total_keyword_hits)
            
            if keyword_stats:
                most_common_keyword = max(keyword_stats.items(), key=lambda x: x[1]['total_count'])
                st.metric("Top Keyword", f"{most_common_keyword[0]} ({most_common_keyword[1]['total_count']})")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("🎯 Live Results")
        
        # Status indicator
        if st.session_state.is_listening:
            st.success("🟢 Listening... Speak into your microphone")
        else:
            st.info("🔴 Not listening. Click 'Start' to begin")
        
        # Process new results
        if st.session_state.is_listening:
            try:
                while not st.session_state.processor.result_queue.empty():
                    result = st.session_state.processor.result_queue.get_nowait()
                    st.session_state.results.append(result)
                    
                    # Update language statistics
                    lang_name = result['language_name']
                    st.session_state.language_stats[lang_name] = st.session_state.language_stats.get(lang_name, 0) + 1
            except queue.Empty:
                pass
        
        # Display recent results
        if st.session_state.results:
            st.subheader("Recent Translations")
            
            # Show last 5 results
            for result in reversed(st.session_state.results[-5:]):
                # Check if this result has keyword matches
                has_keywords = result.get('keyword_matches', {})
                keyword_indicator = " 🔍" if has_keywords else ""
                
                with st.expander(f"🕐 {result['timestamp'].strftime('%H:%M:%S')} - {result['language_name']}{keyword_indicator}", expanded=True):
                    col_orig, col_trans = st.columns(2)
                    
                    with col_orig:
                        st.markdown("**Original Text:**")
                        st.write(result['original_text'])
                        confidence_color = "🟢" if result['confidence'] >= 0.7 else "🟡" if result['confidence'] >= 0.4 else "🔴"
                        st.caption(f"Language: {result['language_name']} ({result['detected_language']}) {confidence_color}")
                        st.caption(f"Detection: {result.get('confidence_level', 'Unknown')} ({result['confidence']:.3f})")
                        if 'recognition_language' in result and result['recognition_language']:
                            st.caption(f"🎤 Speech Recognition: {result['recognition_language']}")
                    
                    with col_trans:
                        st.markdown("**English Translation:**")
                        st.write(result['translated_text'])
                        
                        # Show audio quality information if available
                        if 'audio_quality' in result:
                            aq = result['audio_quality']
                            clarity_emoji = "🟢" if aq['clarity_score'] >= 0.7 else "🟡" if aq['clarity_score'] >= 0.4 else "🔴"
                            noise_emoji = "🟢" if aq['noise_level'] <= 0.3 else "🟡" if aq['noise_level'] <= 0.6 else "🔴"
                            st.caption(f"🎵 Audio: Clarity {aq['clarity_score']:.2f} {clarity_emoji} | Noise {aq['noise_level']:.2f} {noise_emoji}")
                        
                        # Show language characteristics if available
                        if 'language_details' in result and 'characteristics_found' in result['language_details']:
                            chars = result['language_details']['characteristics_found']
                            if chars['common_words'] or chars['sounds_detected']:
                                with st.expander("🔍 Language Analysis", expanded=False):
                                    if chars['common_words']:
                                        st.write(f"**Common words found:** {', '.join(chars['common_words'][:5])}")
                                    if chars['sounds_detected']:
                                        st.write(f"**Language patterns:** {', '.join(chars['sounds_detected'][:3])}")
                                    st.write(f"**Text length:** {result['language_details']['text_length']} chars, {result['language_details']['word_count']} words")
                    
                    # Show keyword matches if any
                    if has_keywords:
                        st.markdown("**🔍 Keyword Matches:**")
                        for keyword, count in has_keywords.items():
                            st.markdown(f"""
                            <div style="
                                background-color: #e3f2fd;
                                border: 1px solid #2196f3;
                                padding: 0.25rem 0.75rem;
                                border-radius: 1rem;
                                margin: 0.25rem 0.25rem 0.25rem 0;
                                display: inline-block;
                                font-size: 0.875rem;
                                font-weight: 500;
                                color: #1976d2;
                            ">
                                🔍 {keyword} ({count})
                            </div>
                            """, unsafe_allow_html=True)
        else:
            st.info("No speech detected yet. Start listening and speak into your microphone.")
    
    with col2:
        st.header("📈 Analytics")
        
        if st.session_state.results:
            # Language distribution chart
            if len(st.session_state.language_stats) > 0:
                fig_pie = create_language_chart(st.session_state.language_stats)
                st.plotly_chart(fig_pie, use_container_width=True)
            
            # Keyword analysis charts (if enabled)
            if st.session_state.keyword_filter_enabled and st.session_state.keywords:
                keyword_stats = st.session_state.processor.keyword_analyzer.get_keyword_stats()
                
                if keyword_stats:
                    st.subheader("🔍 Keyword Analysis")
                    
                    # Keyword frequency chart
                    fig_keywords = create_keyword_frequency_chart(keyword_stats)
                    st.plotly_chart(fig_keywords, use_container_width=True)
                    
                    # Keyword timeline
                    timeline_data = st.session_state.processor.keyword_analyzer.get_keyword_timeline()
                    if timeline_data:
                        fig_keyword_timeline = create_keyword_timeline_chart(timeline_data)
                        st.plotly_chart(fig_keyword_timeline, use_container_width=True)
                    
                    # Show keyword statistics
                    st.write("**Keyword Statistics:**")
                    for keyword, stats in keyword_stats.items():
                        st.metric(
                            f"'{keyword}'",
                            f"{stats['total_count']} occurrences",
                            f"{stats['total_mentions']} mentions"
                        )
            
            # Language detection confidence chart
            if len(st.session_state.results) > 1:
                st.subheader("🎯 Detection Accuracy")
                fig_confidence = create_language_confidence_chart(st.session_state.results)
                st.plotly_chart(fig_confidence, use_container_width=True)
                
                # Detection statistics
                detection_stats = create_language_detection_stats(st.session_state.results)
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Avg Confidence", f"{detection_stats['average_confidence']:.3f}")
                with col2:
                    st.metric("High Confidence %", f"{detection_stats['high_confidence_percentage']:.1f}%")
            
            # Audio Quality Analysis
            audio_quality_results = [r for r in st.session_state.results if 'audio_quality' in r]
            if audio_quality_results:
                st.subheader("🎵 Audio Quality Analysis")
                
                # Audio quality stats
                quality_stats = {
                    'average_clarity': np.mean([r['audio_quality']['clarity_score'] for r in audio_quality_results]),
                    'average_noise': np.mean([r['audio_quality']['noise_level'] for r in audio_quality_results]),
                    'average_signal_quality': np.mean([r['audio_quality']['signal_quality'] for r in audio_quality_results])
                }
                
                # Audio quality metrics
                col1, col2, col3 = st.columns(3)
                with col1:
                    clarity_color = "🟢" if quality_stats['average_clarity'] >= 0.7 else "🟡" if quality_stats['average_clarity'] >= 0.4 else "🔴"
                    st.metric("Avg Clarity", f"{quality_stats['average_clarity']:.3f} {clarity_color}")
                with col2:
                    noise_color = "🟢" if quality_stats['average_noise'] <= 0.3 else "🟡" if quality_stats['average_noise'] <= 0.6 else "🔴"
                    st.metric("Avg Noise Level", f"{quality_stats['average_noise']:.3f} {noise_color}")
                with col3:
                    signal_color = "🟢" if quality_stats['average_signal_quality'] >= 0.7 else "🟡" if quality_stats['average_signal_quality'] >= 0.4 else "🔴"
                    st.metric("Avg Signal Quality", f"{quality_stats['average_signal_quality']:.3f} {signal_color}")
                
                # Audio quality gauge
                gauge_chart = create_audio_quality_gauge(quality_stats)
                st.plotly_chart(gauge_chart, use_container_width=True)
                
                # Audio quality timeline
                quality_timeline = create_audio_quality_chart(st.session_state.results)
                st.plotly_chart(quality_timeline, use_container_width=True)
                
                # Noise vs Confidence correlation
                scatter_chart = create_noise_vs_confidence_scatter(st.session_state.results)
                st.plotly_chart(scatter_chart, use_container_width=True)
                
                # Audio quality recommendations
                recommendations = get_audio_quality_recommendations(st.session_state.processor)
                if recommendations:
                    st.write("**💡 Audio Quality Recommendations:**")
                    for i, rec in enumerate(recommendations[:3], 1):  # Show top 3 recommendations
                        st.info(f"{i}. {rec}")
            
            # Timeline chart
            if len(st.session_state.results) > 1:
                fig_timeline = create_timeline_chart(st.session_state.results)
                st.plotly_chart(fig_timeline, use_container_width=True)
        else:
            st.info("Analytics will appear here once you start detecting speech.")
    
    # Keyword Analysis Dashboard
    if st.session_state.keyword_filter_enabled and st.session_state.keywords and st.session_state.results:
        keyword_stats = st.session_state.processor.keyword_analyzer.get_keyword_stats()
        
        if keyword_stats:
            st.header("🔍 Keyword Analysis Dashboard")
            
            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)
            
            total_keyword_occurrences = sum(stats['total_count'] for stats in keyword_stats.values())
            unique_keywords_found = len(keyword_stats)
            most_common_keyword = max(keyword_stats.items(), key=lambda x: x[1]['total_count']) if keyword_stats else None
            
            with col1:
                st.metric("Total Keyword Hits", total_keyword_occurrences)
            with col2:
                st.metric("Keywords Found", f"{unique_keywords_found}/{len(st.session_state.keywords)}")
            with col3:
                if most_common_keyword:
                    st.metric("Most Common", most_common_keyword[0])
            with col4:
                languages_with_keywords = set()
                for stats in keyword_stats.values():
                    languages_with_keywords.update(stats['languages'])
                st.metric("Languages", len(languages_with_keywords))
            
            # Detailed keyword analysis
            col_left, col_right = st.columns(2)
            
            with col_left:
                # Keyword-Language heatmap
                if len(keyword_stats) > 1:
                    fig_heatmap = create_keyword_language_heatmap(keyword_stats)
                    st.plotly_chart(fig_heatmap, use_container_width=True)
            
            with col_right:
                # Recent keyword matches
                st.subheader("Recent Keyword Matches")
                timeline_data = st.session_state.processor.keyword_analyzer.get_keyword_timeline()
                if timeline_data:
                    # Show last 10 keyword matches
                    recent_matches = sorted(timeline_data, key=lambda x: x['timestamp'], reverse=True)[:10]
                    for match in recent_matches:
                        with st.container():
                            st.write(f"**{match['keyword']}** ({match['count']}x) - {match['timestamp'].strftime('%H:%M:%S')}")
                            st.caption(f"*{match['language']}*: {match['text']}")
                            st.markdown("---")
    
    # Full results table
    if st.session_state.results:
        st.header("📋 Complete Results")
        
        # Create DataFrame for display
        display_results = []
        for result in reversed(st.session_state.results):
            display_row = {
                'Time': result['timestamp'].strftime('%H:%M:%S'),
                'Language': result['language_name'],
                'Original Text': result['original_text'][:50] + '...' if len(result['original_text']) > 50 else result['original_text'],
                'English Translation': result['translated_text'][:50] + '...' if len(result['translated_text']) > 50 else result['translated_text'],
                'Keywords': ', '.join([f"{k}({v})" for k, v in result.get('keyword_matches', {}).items()]) if result.get('keyword_matches') else '',
                'Confidence': f"{result['confidence']:.2f}"
            }
            
            # Add audio quality data if available
            if 'audio_quality' in result:
                aq = result['audio_quality']
                display_row.update({
                    'Audio Clarity': f"{aq['clarity_score']:.2f}",
                    'Noise Level': f"{aq['noise_level']:.2f}",
                    'Signal Quality': f"{aq['signal_quality']:.2f}"
                })
            
            display_results.append(display_row)
        
        df_results = pd.DataFrame(display_results)
        
        st.dataframe(df_results, use_container_width=True)
        
        # Export functionality
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📥 Export All Results as CSV"):
                csv = df_results.to_csv(index=False)
                st.download_button(
                    label="Download Complete Results CSV",
                    data=csv,
                    file_name=f"autotalk_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        with col2:
            # Export keyword analysis
            if st.session_state.keyword_filter_enabled and st.session_state.keywords:
                if st.button("📊 Export Keyword Analysis"):
                    keyword_stats = st.session_state.processor.keyword_analyzer.get_keyword_stats()
                    keyword_df = pd.DataFrame([
                        {
                            'Keyword': keyword,
                            'Total Occurrences': stats['total_count'],
                            'Total Mentions': stats['total_mentions'],
                            'Languages': ', '.join(stats['languages']),
                            'Latest Mention': stats['latest_mention'].strftime('%Y-%m-%d %H:%M:%S') if stats['latest_mention'] else 'N/A'
                        }
                        for keyword, stats in keyword_stats.items()
                    ])
                    
                    csv_keywords = keyword_df.to_csv(index=False)
                    st.download_button(
                        label="Download Keyword Analysis CSV",
                        data=csv_keywords,
                        file_name=f"autotalk_keyword_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
    
    # Auto-refresh when listening
    if st.session_state.is_listening:
        time.sleep(0.5)
        st.rerun()

if __name__ == "__main__":
    main()