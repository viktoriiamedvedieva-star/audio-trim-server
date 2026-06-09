from flask import Flask, request, send_file
from pydub import AudioSegment
from pydub import silence as sil
import io
import os

app = Flask(__name__)

def trim_audio(audio):
    chunks = sil.detect_nonsilent(audio, min_silence_len=100, silence_thresh=-35)
    if not chunks:
        return audio
    
    # Знаходимо перший великий gap (відрізаємо "pause" в кінці)
    for i in range(len(chunks) - 1):
        gap = chunks[i+1][0] - chunks[i][1]
        if gap > 500:
            end = chunks[i][1] + 400
            audio = audio[:end]
            chunks = chunks[:i+1]
            break
    
    # Trim silence від початку і кінця
    if chunks:
        start = max(0, chunks[0][0] - 80)
        end = min(len(audio), chunks[-1][1] + 300)
        audio = audio[start:end]
    
    return audio

@app.route('/trim', methods=['POST'])
def trim():
    if 'file' not in request.files:
        return {'error': 'No file provided'}, 400
    
    file = request.files['file']
    filename = request.form.get('filename', 'output')
    
    # Читаємо аудіо
    audio_bytes = file.read()
    audio = AudioSegment.from_mp3(io.BytesIO(audio_bytes))
    
    # Обрізаємо
    trimmed = trim_audio(audio)
    
    # Конвертуємо в OGG
    output = io.BytesIO()
    trimmed.set_frame_rate(44100).set_channels(2).export(
        output,
        format="ogg",
        codec="libvorbis",
        parameters=["-q:a", "7"]
    )
    output.seek(0)
    
    return send_file(
        output,
        mimetype='audio/ogg',
        as_attachment=True,
        download_name=f'{filename}.ogg'
    )

@app.route('/health', methods=['GET'])
def health():
    return {'status': 'ok'}

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
