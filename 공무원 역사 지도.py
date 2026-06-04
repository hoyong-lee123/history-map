import os
import json
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
import sys
import webbrowser

# 기본 제공되는 예시 문제 (API 키가 없거나 호출에 실패했을 때 작동하는 폴백 데이터)
MOCK_QUESTIONS = [
    {
        "question": "다음 중 고려 시대 몽골의 침입에 맞서 강화도로 천도했을 때 설립된 궁궐 터로, 외규장각이 위치했던 장소는 어디인가?",
        "choices": [
            "1. 강화 고려궁지",
            "2. 공주 공산성",
            "3. 부여 부소산성",
            "4. 서울 경복궁"
        ],
        "answer": 0,
        "explanation": "고려 왕조는 몽골의 침략에 대항하기 위해 1232년 강화도로 도읍을 옮기고 궁궐을 건립하였습니다. 이곳이 강화 고려궁지(사적)이며, 조선 시대에는 이곳에 행궁과 함께 외규장각을 설치하여 왕실 의궤 등을 보관하였습니다.",
        "location": {
            "name": "강화 고려궁지",
            "lat": 37.7512,
            "lng": 126.4846
        }
    },
    {
        "question": "신라 문무왕의 유언에 따라 동해 바다에 시신을 화장하여 장사 지낸 곳으로, '내가 죽으면 동해의 용이 되어 나라를 지키겠다'는 호국 의지가 담긴 수중릉은?",
        "choices": [
            "1. 경주 문무대왕릉",
            "2. 양양 낙산사",
            "3. 부산 해동용궁사",
            "4. 울릉도 독도"
        ],
        "answer": 0,
        "explanation": "경주 문무대왕릉은 신라 제30대 문무왕의 수중릉으로, 동해안에서 약 200m 떨어진 바다 속 대왕암에 위치하고 있습니다. 이는 삼국통일을 완수한 문무왕의 호국 염원이 서린 역사적 유적지입니다.",
        "location": {
            "name": "경주 문무대왕릉",
            "lat": 35.7397,
            "lng": 129.4831
        }
    },
    {
        "question": "1907년 대구에서 시작되어 일제에 진 국채 1,300만 원을 국민들의 모금으로 갚고자 전개된 국채보상운동의 발상지이자 기념관이 위치한 곳은 어디인가?",
        "choices": [
            "1. 서울 탑골공원",
            "2. 대구 국채보상운동기념공원",
            "3. 평양 숭실학교",
            "4. 부산 초량왜관"
        ],
        "answer": 1,
        "explanation": "국채보상운동은 1907년 대구에서 서상돈, 김광제 등의 발기로 시작된 주권 수호 운동입니다. 대구의 국채보상운동기념공원은 이 운동의 정신을 기념하기 위해 조성된 장소입니다.",
        "location": {
            "name": "대구 국채보상운동기념공원",
            "lat": 35.8690,
            "lng": 128.6010
        }
    }
]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 역사 지도 학습기 - 공무원 한국사</title>
    
    <!-- Google Fonts & FontAwesome -->
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Noto+Sans+KR:wght@300;400;500;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    
    <!-- Leaflet Map CSS -->
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    
    <style>
        :root {
            --bg-color: #0b0f19;
            --card-bg: rgba(20, 27, 45, 0.7);
            --border-color: rgba(255, 255, 255, 0.08);
            --text-main: #f3f4f6;
            --text-muted: #9ca3af;
            --primary: #8b5cf6;
            --primary-hover: #a78bfa;
            --accent: #06b6d4;
            --correct: #10b981;
            --incorrect: #ef4444;
            --font-family: 'Outfit', 'Noto Sans KR', sans-serif;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            background-color: var(--bg-color);
            color: var(--text-main);
            font-family: var(--font-family);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            overflow-x: hidden;
            background-image: 
                radial-gradient(at 0% 0%, rgba(139, 92, 246, 0.15) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(6, 182, 212, 0.15) 0px, transparent 50%);
        }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px 40px;
            border-bottom: 1px solid var(--border-color);
            backdrop-filter: blur(12px);
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
            font-size: 1.5rem;
            font-weight: 800;
            background: linear-gradient(135deg, var(--primary), var(--accent));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .api-config {
            display: flex;
            align-items: center;
            gap: 10px;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid var(--border-color);
            padding: 8px 16px;
            border-radius: 30px;
        }

        .api-config input {
            background: transparent;
            border: none;
            color: white;
            outline: none;
            font-size: 0.85rem;
            width: 220px;
        }

        .api-config i {
            color: var(--text-muted);
        }

        main {
            display: flex;
            flex: 1;
            padding: 30px;
            gap: 30px;
            max-width: 1800px;
            margin: 0 auto;
            width: 100%;
            height: calc(100vh - 85px);
        }

        .left-panel {
            flex: 1.2;
            display: flex;
            flex-direction: column;
            gap: 20px;
            overflow-y: auto;
            padding-right: 10px;
        }

        .right-panel {
            flex: 1;
            border-radius: 24px;
            overflow: hidden;
            border: 1px solid var(--border-color);
            position: relative;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
        }

        #map {
            width: 100%;
            height: 100%;
            z-index: 1;
        }

        .glass-card {
            background: var(--card-bg);
            backdrop-filter: blur(16px);
            border: 1px solid var(--border-color);
            border-radius: 24px;
            padding: 30px;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }

        .search-area {
            display: flex;
            gap: 12px;
        }

        .search-area input {
            flex: 1;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 16px 20px;
            color: white;
            font-size: 1rem;
            outline: none;
            transition: all 0.3s;
        }

        .search-area input:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.2);
        }

        .btn {
            background: linear-gradient(135deg, var(--primary), #7c3aed);
            color: white;
            border: none;
            border-radius: 16px;
            padding: 16px 28px;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 1rem;
            transition: all 0.3s;
        }

        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(139, 92, 246, 0.4);
        }

        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }

        .quiz-container {
            display: flex;
            flex-direction: column;
            gap: 24px;
        }

        .quiz-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.9rem;
        }

        .badge {
            background: rgba(139, 92, 246, 0.15);
            color: var(--primary-hover);
            padding: 6px 14px;
            border-radius: 30px;
            font-weight: 600;
            border: 1px solid rgba(139, 92, 246, 0.3);
        }

        .location-badge {
            display: flex;
            align-items: center;
            gap: 6px;
            color: var(--accent);
            cursor: pointer;
            font-weight: 500;
        }

        .location-badge:hover {
            text-decoration: underline;
        }

        .question-text {
            font-size: 1.25rem;
            font-weight: 600;
            line-height: 1.6;
        }

        .choices-grid {
            display: grid;
            grid-template-columns: 1fr;
            gap: 12px;
        }

        .choice-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 18px 24px;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            font-size: 1.05rem;
            position: relative;
            overflow: hidden;
        }

        .choice-card:hover:not(.disabled) {
            background: rgba(255, 255, 255, 0.07);
            border-color: var(--primary);
            transform: translateX(5px);
        }

        .choice-card.correct {
            background: rgba(16, 185, 129, 0.1) !important;
            border-color: var(--correct) !important;
            color: var(--correct);
            font-weight: 600;
        }

        .choice-card.incorrect {
            background: rgba(239, 68, 68, 0.1) !important;
            border-color: var(--incorrect) !important;
            color: var(--incorrect);
        }

        .explanation-box {
            background: rgba(255, 255, 255, 0.02);
            border-left: 4px solid var(--primary);
            border-radius: 0 16px 16px 0;
            padding: 20px;
            margin-top: 10px;
            display: none;
            animation: fadeIn 0.5s ease forwards;
        }

        .explanation-title {
            font-weight: 700;
            margin-bottom: 8px;
            color: var(--primary-hover);
        }

        .explanation-text {
            line-height: 1.6;
            font-size: 0.95rem;
            color: #d1d5db;
        }

        /* Leaflet Dark Mode Custom Styles */
        .leaflet-container {
            background: #111b2d !important;
        }
        .leaflet-bar a {
            background-color: var(--card-bg) !important;
            color: white !important;
            border-color: var(--border-color) !important;
        }
        .leaflet-popup-content-wrapper {
            background: #151d30 !important;
            color: white !important;
            border: 1px solid var(--border-color) !important;
            border-radius: 12px !important;
            font-family: var(--font-family);
        }
        .leaflet-popup-tip {
            background: #151d30 !important;
        }

        /* Shimmer loading effect */
        .loading-shimmer {
            background: linear-gradient(90deg, rgba(255,255,255,0.03) 25%, rgba(255,255,255,0.08) 50%, rgba(255,255,255,0.03) 75%);
            background-size: 200% 100%;
            animation: loading 1.5s infinite;
        }

        @keyframes loading {
            0% { background-position: 200% 0; }
            100% { background-position: -200% 0; }
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .welcome-view {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 60px 40px;
            height: 100%;
        }

        .welcome-icon {
            font-size: 4rem;
            background: linear-gradient(135deg, var(--primary), var(--accent));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 24px;
        }

        .welcome-view h2 {
            font-size: 1.8rem;
            font-weight: 800;
            margin-bottom: 12px;
        }

        .welcome-view p {
            color: var(--text-muted);
            max-width: 450px;
            line-height: 1.6;
        }
    </style>
</head>
<body>

    <header>
        <div class="logo">
            <i class="fa-solid fa-map-location-dot"></i>
            <span>AI 역사 지도 학습기</span>
        </div>
        <div class="api-config">
            <i class="fa-solid fa-key"></i>
            <input type="password" id="apiKey" placeholder="Gemini API Key 입력 (미입력시 예시 실행)" />
        </div>
    </header>

    <main>
        <div class="left-panel">
            <div class="glass-card">
                <div class="search-area">
                    <input type="text" id="topicInput" placeholder="예: 조선 전기, 근현대사, 임진왜란, 삼국 시대" value="조선 시대" />
                    <button class="btn" id="generateBtn" onclick="generateQuiz()">
                        <i class="fa-solid fa-brain"></i>
                        <span>AI 문제 생성</span>
                    </button>
                </div>
            </div>

            <div class="glass-card quiz-card" style="flex: 1; display: flex; flex-direction: column;">
                <div id="welcomeView" class="welcome-view">
                    <div class="welcome-icon"><i class="fa-solid fa-compass-drafting"></i></div>
                    <h2>역사 지도로 공부하는 한국사</h2>
                    <p>원하는 시대나 키워드를 입력해 보세요. AI가 객관식 문제를 출제하고, 정답 확인과 동시에 지도를 해당 사건의 역사적 장소로 안내합니다.</p>
                </div>

                <div id="quizContainer" class="quiz-container" style="display: none;">
                    <div class="quiz-meta">
                        <span class="badge" id="categoryBadge">조선 시대</span>
                        <div class="location-badge" onclick="focusMap()">
                            <i class="fa-solid fa-location-crosshairs"></i>
                            <span id="locationName">강화 고려궁지</span>
                        </div>
                    </div>
                    
                    <div class="question-text" id="questionText">
                        문제가 출제되는 중입니다...
                    </div>
                    
                    <div class="choices-grid" id="choicesGrid">
                        <!-- Choices will be dynamically added here -->
                    </div>

                    <div class="explanation-box" id="explanationBox">
                        <div class="explanation-title" id="explanationResult">정답 해설</div>
                        <div class="explanation-text" id="explanationText">
                            해설 내용이 여기에 들어갑니다.
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <div class="right-panel">
            <div id="map"></div>
        </div>
    </main>

    <!-- Leaflet Map JS -->
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        let map;
        let marker;
        let currentQuizData = null;

        // Initialize Map
        function initMap() {
            // Center of Korea initially
            map = L.map('map', {
                zoomControl: false
            }).setView([36.2684, 127.6358], 7);

            // Dark Matter Tile Layer (Premium styling matching the dark theme dashboard)
            L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
                attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
                subdomains: 'abcd',
                maxZoom: 20
            }).addTo(map);

            L.control.zoom({
                position: 'bottomright'
            }).addTo(map);
        }

        window.onload = initMap;

        // Focus map on the target coordinate
        function focusMap() {
            if (currentQuizData && currentQuizData.location) {
                const loc = currentQuizData.location;
                map.flyTo([loc.lat, loc.lng], 14, {
                    animate: true,
                    duration: 1.5
                });
            }
        }

        // Generate Quiz
        async function generateQuiz() {
            const topic = document.getElementById('topicInput').value.strip || document.getElementById('topicInput').value;
            const apiKey = document.getElementById('apiKey').value;
            const btn = document.getElementById('generateBtn');
            const welcomeView = document.getElementById('welcomeView');
            const quizContainer = document.getElementById('quizContainer');
            const explanationBox = document.getElementById('explanationBox');

            if (!topic) {
                alert("키워드를 입력해 주세요.");
                return;
            }

            // UI State updates
            btn.disabled = true;
            btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>생성 중...</span>`;
            explanationBox.style.display = 'none';
            
            try {
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        topic: topic,
                        api_key: apiKey
                    })
                });

                if (!response.ok) {
                    throw new Error("서버 통신 실패");
                }

                const data = await response.json();
                currentQuizData = data;

                // Show quiz panel
                welcomeView.style.display = 'none';
                quizContainer.style.display = 'flex';

                // Populate quiz
                document.getElementById('categoryBadge').innerText = topic;
                document.getElementById('locationName').innerText = data.location.name;
                document.getElementById('questionText').innerText = data.question;

                const choicesGrid = document.getElementById('choicesGrid');
                choicesGrid.innerHTML = '';
                
                data.choices.forEach((choice, index) => {
                    const card = document.createElement('div');
                    card.className = 'choice-card';
                    card.innerText = choice;
                    card.onclick = () => selectChoice(index, card);
                    choicesGrid.appendChild(card);
                });

                // Update Map
                if (marker) {
                    map.removeLayer(marker);
                }

                marker = L.marker([data.location.lat, data.location.lng]).addTo(map);
                marker.bindPopup(`<b>${data.location.name}</b><br>관련 역사 유적지/사건`).openPopup();
                
                map.flyTo([data.location.lat, data.location.lng], 13, {
                    animate: true,
                    duration: 1.5
                });

            } catch (error) {
                console.error(error);
                alert("문제를 가져오는 중 오류가 발생했습니다.");
            } finally {
                btn.disabled = false;
                btn.innerHTML = `<i class="fa-solid fa-brain"></i> <span>AI 문제 생성</span>`;
            }
        }

        // Handle answer selection
        function selectChoice(index, cardElement) {
            if (!currentQuizData) return;

            const cards = document.querySelectorAll('.choice-card');
            cards.forEach(card => card.classList.add('disabled'));

            const answer = currentQuizData.answer;
            const explanationBox = document.getElementById('explanationBox');
            const explanationResult = document.getElementById('explanationResult');
            const explanationText = document.getElementById('explanationText');

            if (index === answer) {
                cardElement.classList.add('correct');
                explanationResult.innerHTML = `<i class="fa-solid fa-circle-check" style="color:var(--correct)"></i> <span style="color:var(--correct)">정답입니다!</span>`;
            } else {
                cardElement.classList.add('incorrect');
                cards[answer].classList.add('correct');
                explanationResult.innerHTML = `<i class="fa-solid fa-circle-xmark" style="color:var(--incorrect)"></i> <span style="color:var(--incorrect)">틀렸습니다.</span>`;
            }

            explanationText.innerText = currentQuizData.explanation;
            explanationBox.style.display = 'block';

            // Smooth pan to location when user confirms answer
            focusMap();
        }
    </script>
</body>
</html>
"""

class HistoryQuizHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Mute standard HTTP logging to console for cleaner CLI presentation
        return

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/api/generate":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length).decode('utf-8')
            try:
                params = json.loads(post_data)
            except Exception:
                params = {}

            topic = params.get("topic", "조선 시대")
            api_key = params.get("api_key", "").strip()

            result_data = None

            # API Key가 있는 경우 Gemini API 호출 시도
            if api_key:
                try:
                    result_data = self.call_gemini_api(api_key, topic)
                except Exception as e:
                    print(f"Gemini API 호출 실패, 예시 문제로 대체합니다. 오류: {e}")

            # API Key가 없거나 API 호출에 실패한 경우 폴백 mock 데이터 제공
            if not result_data:
                import random
                result_data = random.choice(MOCK_QUESTIONS)

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(result_data, ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def call_gemini_api(self, api_key, topic):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        
        prompt = f"""
        공무원 한국사 시험 스타일의 4지선다형 객관식 문제를 하나 생성하고, 해당 사건/문화재/유적지 등과 관련된 역사적 장소의 위도(lat)와 경도(lng) 정보를 함께 제공해주세요. 
        반드시 한국 영토 안의 실제 역사적 장소 정보여야 합니다.

        주제 또는 시대 키워드: {topic}

        반드시 아래의 구조를 지닌 순수한 JSON 데이터로만 출력해 주세요. 마크다운 기호(예: ```json)나 불필요한 공백/설명 텍스트는 절대 포함하지 마십시오.

        {{
          "question": "문제 본문",
          "choices": ["1. 보기1", "2. 보기2", "3. 보기3", "4. 보기4"],
          "answer": 0, // 정답 보기의 인덱스 번호 (0 ~ 3)
          "explanation": "이 문제의 상세한 역사 해설",
          "location": {{
            "name": "역사적 유적지/사건 장소의 이름 (예: 강화도 고려궁지, 공주 공산성)",
            "lat": 37.7512, // 실제 해당 장소의 위도 (Float 형태)
            "lng": 126.4846  // 실제 해당 장소의 경도 (Float 형태)
          }}
        }}
        """

        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )

        with urllib.request.urlopen(req, timeout=15) as response:
            res_body = response.read().decode('utf-8')
            res_json = json.loads(res_body)
            raw_text = res_json['candidates'][0]['content']['parts'][0]['text'].strip()
            
            # API 반환 텍스트에서 불필요한 백틱 마크다운이 혹시 섞여 있을 경우를 대비하여 파싱
            if "```" in raw_text:
                if "```json" in raw_text:
                    raw_text = raw_text.split("```json")[1].split("```")[0].strip()
                else:
                    raw_text = raw_text.split("```")[1].split("```")[0].strip()

            return json.loads(raw_text)

def run_server(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, HistoryQuizHandler)
    print("=" * 60)
    print(f"★ AI 역사 지도 학습기 서버가 실행되었습니다! ★")
    print(f"접속 주소: http://localhost:{port}")
    print("=" * 60)
    
    # 자동으로 브라우저 열기
    try:
        webbrowser.open(f"http://localhost:{port}")
    except Exception:
        pass

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
        sys.exit(0)

if __name__ == "__main__":
    # 포트 8000으로 서버 기동
    run_server(port=8000)
