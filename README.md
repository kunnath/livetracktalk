# AutoTalk - Real-time Speech Identification & Translation

A comprehensive real-time speech recognition, translation, and audio quality analysis application built with Python and Streamlit that can:

- 🎤 **Real-time Speech Recognition**: Continuously listen to audio input from your microphone
- 🌍 **Language Identification**: Automatically detect the language being spoken
- 🔄 **Real-time Translation**: Translate detected speech to English instantly
- 🎵 **Audio Quality Monitoring**: Real-time analysis of audio clarity, noise levels, and signal quality
- 🔍 **Keyword Analysis**: Track specific words/phrases with real-time filtering and analysis
- 📊 **Advanced Analytics**: Visualize language distribution, keyword trends, detection timelines, and audio quality
- 📥 **Comprehensive Export**: Download translation history, keyword analysis, and audio quality data as CSV

## Features

### Core Functionality
- **Continuous Listening**: Background audio processing with real-time results
- **Multi-language Support**: Supports 50+ languages with automatic detection
- **High Accuracy**: Uses Google's Speech Recognition and Translation APIs
- **Audio Quality Analysis**: Real-time monitoring of audio clarity, noise levels, and signal quality
- **Keyword Filtering**: Track specific words/phrases with customizable filters
- **Advanced Analytics**: Real-time charts showing language distribution, keyword trends, and timelines
- **Smart Analysis**: Preset keyword categories for business, education, medical, and emotion tracking

### User Interface
- **Clean Dashboard**: Intuitive Streamlit interface with real-time updates
- **Live Results**: See translations as they happen
- **Statistics Panel**: Track detection metrics and most common languages
- **Export Functionality**: Save your translation history

## Installation

1. **Clone or download this repository**
```bash
cd /Users/kunnath/Projects/autotalk
```

2. **Install Python dependencies**
```bash
pip install -r requirements.txt
```

3. **Install system dependencies (macOS)**
```bash
# Install PortAudio for PyAudio
brew install portaudio

# If you encounter issues with PyAudio, try:
pip install --global-option='build_ext' --global-option='-I/opt/homebrew/include' --global-option='-L/opt/homebrew/lib' pyaudio
```

## Usage

1. **Start the application**
```bash
streamlit run app.py
```

2. **Open your browser** and navigate to `http://localhost:8501`

3. **Grant microphone permissions** when prompted by your browser

4. **Click "Start"** to begin real-time speech detection

5. **Enable Keyword Analysis** (optional):
   - Check "Enable Keyword Analysis" in the sidebar
   - Add custom keywords or use preset categories
   - Choose from Business, Education, Medical, or Emotion presets

6. **Speak into your microphone** in any supported language

7. **View results** in real-time:
   - Original text in detected language
   - English translation
   - Language identification
   - Keyword matches with occurrence counts
   - Confidence scores

## Supported Languages

The application supports 50+ languages including:
- **European**: English, Spanish, French, German, Italian, Portuguese, Dutch, Russian, etc.
- **Asian**: Chinese (Simplified/Traditional), Japanese, Korean, Hindi, Arabic, Thai, etc.
- **Indian**: Hindi, Bengali, Tamil, Telugu, Gujarati, Marathi, Punjabi, etc.
- **Others**: Swahili, Hebrew, Turkish, Vietnamese, and many more

## Features in Detail

### Real-time Processing
- Continuous audio capture and processing
- Non-blocking interface with background threading
- Automatic noise adjustment for better accuracy

### Language Detection
- Automatic language identification using Google's detection algorithms
- Confidence scoring for detection accuracy
- Support for mixed-language conversations

### Translation
- Instant translation to English
- Preserves original text alongside translation
- Error handling for unsupported languages

### Analytics
- **Language Distribution**: Pie chart showing detected languages
- **Timeline View**: Scatter plot of detections over time
- **Statistics**: Real-time metrics and counters
- **Export**: CSV download of complete session history

## Troubleshooting

### Common Issues

1. **`ModuleNotFoundError: No module named 'speech_recognition'`**
   - **Problem**: Running `streamlit run app.py` directly instead of using the virtual environment
   - **Solution**: Use the provided run script:
     ```bash
     ./run.sh
     ```
   - **Alternative**: Manually activate virtual environment:
     ```bash
     source .venv/bin/activate
     .venv/bin/python -m streamlit run app.py
     ```

2. **Microphone not working**
   - Check browser permissions for microphone access
   - Ensure your microphone is properly connected
   - Try refreshing the page and granting permissions again

3. **PyAudio installation issues on macOS**
   ```bash
   # Install PortAudio first
   brew install portaudio
   
   # Then install PyAudio with proper flags
   pip install --global-option='build_ext' --global-option='-I/opt/homebrew/include' --global-option='-L/opt/homebrew/lib' pyaudio
   ```

4. **Speech recognition not working**
   - Ensure you have a stable internet connection (uses Google APIs)
   - Speak clearly and at normal volume
   - Check if your microphone is set as the default input device

5. **Translation errors**
   - Some languages may not be supported for translation
   - Very short phrases might not be detected accurately
   - Background noise can affect recognition quality

## Technical Details

### Architecture
- **Frontend**: Streamlit web interface
- **Speech Recognition**: Google Speech Recognition API
- **Language Detection**: Google Translate language detection
- **Translation**: Google Translate API
- **Audio Processing**: PyAudio for microphone input
- **Visualization**: Plotly for interactive charts

### Performance
- Real-time processing with minimal latency
- Background threading for non-blocking UI
- Efficient queue-based audio processing
- Memory-efficient result storage

## Future Enhancements

- [ ] Support for offline speech recognition
- [ ] Custom language model training
- [ ] Voice activity detection
- [ ] Speaker identification
- [ ] Integration with other translation services
- [ ] Mobile app version
- [ ] WebRTC support for better audio quality

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

---

**Made with ❤️ using Python and Streamlit**# livetracktalk
