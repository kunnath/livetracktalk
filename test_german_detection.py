#!/usr/bin/env python3
"""
Test script for German language detection in AutoTalk
"""

import sys
import os
sys.path.append('/Users/kunnath/Projects/autotalk')

from app import EnhancedLanguageDetector, LANGUAGE_NAMES

def test_german_detection():
    """Test German language detection with various German texts"""
    
    detector = EnhancedLanguageDetector()
    
    # Test phrases in German
    german_test_phrases = [
        "Guten Tag, wie geht es Ihnen?",  # Good day, how are you?
        "Ich spreche Deutsch",            # I speak German
        "Das ist ein schönes Haus",      # That is a beautiful house
        "Können Sie mir helfen?",         # Can you help me?
        "Wo ist der Bahnhof?",           # Where is the train station?
        "Vielen Dank für Ihre Hilfe",    # Thank you very much for your help
        "Die deutsche Sprache ist interessant",  # The German language is interesting
        "Ich bin aus Deutschland",       # I am from Germany
        "Wir gehen heute ins Kino",     # We are going to the cinema today
        "Das Wetter ist heute schön"     # The weather is nice today
    ]
    
    print("🔍 Testing German Language Detection\n")
    print("=" * 60)
    
    total_tests = len(german_test_phrases)
    correct_detections = 0
    
    for i, phrase in enumerate(german_test_phrases, 1):
        print(f"\n🧪 Test {i}: '{phrase}'")
        
        # Test with enhanced detection
        detected_lang, confidence = detector.detect_language_enhanced(phrase)
        language_name = LANGUAGE_NAMES.get(detected_lang, detected_lang.title())
        
        # Check if correctly detected as German
        is_correct = detected_lang == 'de'
        if is_correct:
            correct_detections += 1
            status = "✅ CORRECT"
        else:
            status = "❌ INCORRECT"
        
        print(f"   Detected: {language_name} ({detected_lang})")
        print(f"   Confidence: {confidence:.3f}")
        print(f"   Status: {status}")
        
        # Get detailed analysis
        details = detector.get_language_details(detected_lang, confidence, phrase)
        if 'characteristics_found' in details:
            chars = details['characteristics_found']
            if chars['common_words']:
                print(f"   German words found: {chars['common_words'][:5]}")
            if chars['sounds_detected']:
                print(f"   German sounds found: {chars['sounds_detected'][:3]}")
    
    print("\n" + "=" * 60)
    accuracy = (correct_detections / total_tests) * 100
    print(f"📊 RESULTS: {correct_detections}/{total_tests} correct ({accuracy:.1f}% accuracy)")
    
    if accuracy < 70:
        print("\n⚠️  LOW ACCURACY DETECTED!")
        print("Possible issues:")
        print("1. German language patterns may need improvement")
        print("2. Detection method weights might need adjustment") 
        print("3. Google Speech Recognition might not be returning German text properly")
        print("4. LangDetect library might have issues with German")
    elif accuracy < 90:
        print("\n⚡ MODERATE ACCURACY - Some improvements possible")
    else:
        print("\n🎉 EXCELLENT ACCURACY!")
    
    return accuracy

def test_detection_methods():
    """Test individual detection methods for German"""
    
    detector = EnhancedLanguageDetector()
    test_phrase = "Guten Tag, wie geht es Ihnen heute?"
    
    print(f"\n🔬 Testing Detection Methods for: '{test_phrase}'\n")
    
    # Test langdetect
    try:
        from langdetect import detect, detect_langs
        langdetect_result = detect(test_phrase)
        langdetect_probs = detect_langs(test_phrase)
        print(f"🔹 LangDetect: {langdetect_result}")
        print(f"   Probabilities: {[(lang.lang, lang.prob) for lang in langdetect_probs[:3]]}")
    except Exception as e:
        print(f"🔹 LangDetect: ERROR - {e}")
    
    # Test pattern matching
    pattern_result = detector._pattern_based_detection(test_phrase)
    if pattern_result:
        print(f"🔹 Pattern Matching: {pattern_result['language']} (confidence: {pattern_result['confidence']:.3f})")
    else:
        print("🔹 Pattern Matching: No match found")
    
    # Test character analysis
    char_result = detector._character_based_detection(test_phrase)
    if char_result:
        print(f"🔹 Character Analysis: {char_result['language']} (confidence: {char_result['confidence']:.3f})")
    else:
        print("🔹 Character Analysis: No match found")
    
    # Test Google Translate detection (if available)
    try:
        from deep_translator import GoogleTranslator
        translator = GoogleTranslator(source='auto', target='en')
        # Note: deep_translator doesn't provide language detection directly
        print("🔹 Google Translate: Available (used indirectly)")
    except Exception as e:
        print(f"🔹 Google Translate: ERROR - {e}")

def main():
    """Run all German detection tests"""
    print("🇩🇪 AutoTalk German Language Detection Test")
    print("=" * 60)
    
    # Test overall detection accuracy
    accuracy = test_german_detection()
    
    # Test individual methods
    test_detection_methods()
    
    # Provide recommendations
    print("\n💡 RECOMMENDATIONS:")
    if accuracy < 70:
        print("1. Check if German language patterns are properly loaded")
        print("2. Verify that langdetect library supports German properly")
        print("3. Test with longer German sentences")
        print("4. Consider adjusting method weights to favor pattern matching for German")
    else:
        print("1. German detection is working well!")
        print("2. Try speaking longer German phrases for better accuracy")
        print("3. Ensure clear pronunciation for best results")

if __name__ == "__main__":
    main()