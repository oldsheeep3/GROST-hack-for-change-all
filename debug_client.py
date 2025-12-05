"""
デバッグ用STT入力Webクライアント

STT入力をシミュレートするための簡易HTTPサーバー
ブラウザから手動でテキスト入力を送信できます
"""

import asyncio
import logging
from aiohttp import web
import json
from datetime import datetime

from utils.getScript import stt_handler

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DebugSTTClient:
    """デバッグ用STTクライアント"""
    
    def __init__(self, host='0.0.0.0', port=8888):
        self.host = host
        self.port = port
        self.app = web.Application()
        self._setup_routes()
        self.input_queue = None
        
    def _setup_routes(self):
        """ルート設定"""
        self.app.router.add_get('/', self.index)
        self.app.router.add_post('/send', self.send_input)
        self.app.router.add_get('/status', self.status)
        
    async def index(self, request):
        """メインページ"""
        html = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GROST デバッグクライアント</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .container {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            padding: 40px;
            max-width: 600px;
            width: 100%;
        }
        
        h1 {
            color: #667eea;
            margin-bottom: 10px;
            font-size: 28px;
        }
        
        .subtitle {
            color: #666;
            margin-bottom: 30px;
            font-size: 14px;
        }
        
        .status {
            background: #f0f9ff;
            border-left: 4px solid #0ea5e9;
            padding: 15px;
            margin-bottom: 25px;
            border-radius: 8px;
        }
        
        .status-title {
            color: #0369a1;
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .status-info {
            color: #0c4a6e;
            font-size: 14px;
        }
        
        .input-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            color: #333;
            font-weight: 600;
            margin-bottom: 8px;
        }
        
        textarea {
            width: 100%;
            padding: 15px;
            border: 2px solid #e2e8f0;
            border-radius: 10px;
            font-size: 16px;
            font-family: inherit;
            resize: vertical;
            min-height: 120px;
            transition: border-color 0.3s;
        }
        
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .button-group {
            display: flex;
            gap: 10px;
        }
        
        button {
            flex: 1;
            padding: 15px 30px;
            font-size: 16px;
            font-weight: 600;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .btn-send {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        
        .btn-send:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(102, 126, 234, 0.4);
        }
        
        .btn-clear {
            background: #e2e8f0;
            color: #475569;
        }
        
        .btn-clear:hover {
            background: #cbd5e1;
        }
        
        #response {
            margin-top: 25px;
            padding: 20px;
            background: #f8fafc;
            border-radius: 10px;
            display: none;
        }
        
        #response.show {
            display: block;
        }
        
        #response.success {
            background: #f0fdf4;
            border-left: 4px solid #22c55e;
        }
        
        #response.error {
            background: #fef2f2;
            border-left: 4px solid #ef4444;
        }
        
        .response-title {
            font-weight: bold;
            margin-bottom: 8px;
        }
        
        .response-content {
            font-size: 14px;
            color: #475569;
        }
        
        .examples {
            margin-top: 30px;
            padding-top: 30px;
            border-top: 2px solid #e2e8f0;
        }
        
        .examples h3 {
            color: #333;
            margin-bottom: 15px;
            font-size: 18px;
        }
        
        .example-item {
            background: #f8fafc;
            padding: 12px;
            margin-bottom: 10px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s;
            border: 2px solid transparent;
        }
        
        .example-item:hover {
            background: #f1f5f9;
            border-color: #667eea;
            transform: translateX(5px);
        }
        
        .example-text {
            color: #475569;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎤 GROST デバッグクライアント</h1>
        <p class="subtitle">STT入力シミュレーター</p>
        
        <div class="status">
            <div class="status-title">⚡ システム状態</div>
            <div class="status-info" id="statusText">接続確認中...</div>
        </div>
        
        <div class="input-group">
            <label for="inputText">📝 テキスト入力</label>
            <textarea 
                id="inputText" 
                placeholder="ここに質問やテキストを入力してください&#10;&#10;例：&#10;- 労働基準法について教えて&#10;- 最近の国会で何が議論されていますか？&#10;- 憲法第9条の内容は？"
            ></textarea>
        </div>
        
        <div class="button-group">
            <button class="btn-send" onclick="sendInput()">📤 送信</button>
            <button class="btn-clear" onclick="clearInput()">🗑️ クリア</button>
        </div>
        
        <div id="response"></div>
        
        <div class="examples">
            <h3>💡 国会発言サンプル（リアルタイム要約テスト）</h3>
            <div class="example-item" onclick="setExample('政府といたしましては、少子化対策につきまして、喫緊の課題として認識しておりまして、子育て支援策の充実に向けて全力で取り組んでまいる所存でございます。')">
                <div class="example-text">🎯 形式的な発言→カジュアル変換テスト</div>
            </div>
            <div class="example-item" onclick="setExample('令和六年度予算案におきましては、防衛費につきまして、GDP比二パーセントの達成に向けた増額を計上させていただいております。')">
                <div class="example-text">💰 予算に関する発言</div>
            </div>
            <div class="example-item" onclick="setExample('この法案は、働き方改革の一環として、労働者の権利を保護し、より良い労働環境を実現するために必要不可欠であると考えております。')">
                <div class="example-text">⚖️ 法案に関する発言</div>
            </div>
            <div class="example-item" onclick="setExample('我が国におきましては、デジタル化の推進が喫緊の課題となっておりまして、政府といたしましても、DX推進に向けて努力してまいる所存でございます。')">
                <div class="example-text">💻 デジタル化に関する発言</div>
            </div>
            <div class="example-item" onclick="setExample('地方創生の観点から申し上げますと、地方における雇用の確保、若者の定着、さらには地域経済の活性化といった複合的な課題に対しまして、総合的な施策を講じていく必要があると認識しております。')">
                <div class="example-text">📏 長文→短縮テスト</div>
            </div>
            <div class="example-item" onclick="setExample('子育て支援は政府の重要な政策の一つでございます。')">
                <div class="example-text">🔁 重複テスト（1つ目の後に送信）</div>
            </div>
        </div>
    </div>
    
    <script>
        // ステータス確認
        async function checkStatus() {
            try {
                const response = await fetch('/status');
                const data = await response.json();
                const statusText = document.getElementById('statusText');
                statusText.textContent = `✅ 接続成功 | ポート: ${data.port} | 起動時刻: ${data.start_time}`;
            } catch (error) {
                document.getElementById('statusText').textContent = '❌ 接続エラー';
            }
        }
        
        // 入力送信
        async function sendInput() {
            const inputText = document.getElementById('inputText').value.trim();
            const responseDiv = document.getElementById('response');
            
            if (!inputText) {
                showResponse('エラー', 'テキストを入力してください', 'error');
                return;
            }
            
            try {
                const response = await fetch('/send', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ text: inputText })
                });
                
                const data = await response.json();
                
                if (data.status === 'success') {
                    showResponse(
                        '送信成功 ✅',
                        `入力が処理キューに追加されました\\n\\nテキスト: "${data.text}"\\n送信時刻: ${data.timestamp}`,
                        'success'
                    );
                } else {
                    showResponse('エラー', data.message || '送信に失敗しました', 'error');
                }
            } catch (error) {
                showResponse('エラー', `通信エラー: ${error.message}`, 'error');
            }
        }
        
        // レスポンス表示
        function showResponse(title, message, type) {
            const responseDiv = document.getElementById('response');
            responseDiv.className = `show ${type}`;
            responseDiv.innerHTML = `
                <div class="response-title">${title}</div>
                <div class="response-content">${message.replace(/\\n/g, '<br>')}</div>
            `;
        }
        
        // クリア
        function clearInput() {
            document.getElementById('inputText').value = '';
            document.getElementById('response').className = '';
        }
        
        // 例文セット
        function setExample(text) {
            document.getElementById('inputText').value = text;
            document.getElementById('inputText').focus();
        }
        
        // 初期化
        checkStatus();
        setInterval(checkStatus, 5000);
        
        // Enterキーで送信（Shift+Enterで改行）
        document.getElementById('inputText').addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendInput();
            }
        });
    </script>
</body>
</html>
        """
        return web.Response(text=html, content_type='text/html')
    
    async def send_input(self, request):
        """入力を受け取ってSTTハンドラーのキューに追加"""
        try:
            data = await request.json()
            text = data.get('text', '').strip()
            
            if not text:
                return web.json_response({
                    'status': 'error',
                    'message': 'テキストが空です'
                }, status=400)
            
            # STTハンドラーのキューに追加
            if hasattr(stt_handler, 'input_queue') and stt_handler.input_queue:
                await stt_handler.input_queue.put(text)
                logger.info(f"Input queued: {text}")
                
                return web.json_response({
                    'status': 'success',
                    'text': text,
                    'timestamp': datetime.now().isoformat()
                })
            else:
                return web.json_response({
                    'status': 'error',
                    'message': 'STTハンドラーが初期化されていません'
                }, status=500)
                
        except Exception as e:
            logger.error(f"Error processing input: {e}")
            return web.json_response({
                'status': 'error',
                'message': str(e)
            }, status=500)
    
    async def status(self, request):
        """ステータス情報を返す"""
        return web.json_response({
            'status': 'running',
            'port': self.port,
            'start_time': datetime.now().isoformat()
        })
    
    async def start(self):
        """サーバー起動"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, self.host, self.port)
        await site.start()
        
        logger.info("=" * 60)
        logger.info(f"🌐 デバッグクライアント起動")
        logger.info(f"📍 URL: http://localhost:{self.port}")
        logger.info(f"💡 ブラウザでアクセスしてテキスト入力をテストできます")
        logger.info("=" * 60)


async def main():
    """メイン処理"""
    # STTハンドラーにキューを設定
    if not hasattr(stt_handler, 'input_queue'):
        stt_handler.input_queue = asyncio.Queue()
    
    # デバッグクライアント起動
    client = DebugSTTClient(host='0.0.0.0', port=8888)
    await client.start()
    
    # 永続化
    try:
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        logger.info("デバッグクライアント終了")


if __name__ == '__main__':
    asyncio.run(main())
