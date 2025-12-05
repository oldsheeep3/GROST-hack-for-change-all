init:
	@if command -v pyenv >/dev/null 2>&1; then \
		echo "pyenv already installed, skipping installation."; \
	else \
		curl -fsSL https://pyenv.run | bash; \
		echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.bashrc; \
		echo 'export PATH="$PYENV_ROOT/bin:$PATH"' >> ~/.bashrc; \
		# Add pyenv init lines to ~/.bashrc in a safe, POSIX-friendly way; \
		printf '%s\n' 'if command -v pyenv >/dev/null 2>&1' 'then' '  pyenv init --path' 'fi' >> ~/.bashrc; \
	fi
	# Source bashrc for the remainder of this Makefile recipe where possible
	. ~/.bashrc || true
	# Update pyenv and ensure 'latest' is installed (use -s to skip if already present)
	pyenv update || true
	pyenv install -s latest || true
	pyenv local latest || true

	python -m venv venv
	. venv/bin/activate; \
	pip install --upgrade pip; \
	pip install -r requirements.txt

	@echo "Python environment initialized."
	@echo '==== usage ===='
	@echo 'Run "source ~/.bashrc" to apply pyenv settings.'
	@echo 'Run "source venv/bin/activate" to activate the Python virtual environment.'


setup:
	. venv/bin/activate; \
	pip install -r requirements.txt

start: setup
	@echo "Starting GROST system..."
	@echo "================================================"
	@echo "STT入力待機モード - テキストを入力してください"
	@echo "（Ctrl+Cで終了）"
	@echo "================================================"
	. venv/bin/activate; \
	python main.py

# 待機モード（STT入力待ちのみ）
wait:
	@echo "待機モード起動..."
	@echo "================================================"
	@echo "システムは待機中です"
	@echo "STT入力を待機しています..."
	@echo "================================================"
	@while true; do \
		echo "[$(shell date '+%H:%M:%S')] 待機中..."; \
		sleep 5; \
	done

# デバッグモード（ログ出力）
debug: setup
	@echo "デバッグモードで起動..."
	. venv/bin/activate; \
	python -u main.py

# Webクライアント付きデバッグモード
web-debug: setup
	@echo "================================================"
	@echo "🚀 Webクライアント付きデバッグモード起動"
	@echo "================================================"
	@echo "📍 ブラウザで http://localhost:8888 にアクセス"
	@echo "💡 GUIからテキスト入力をテストできます"
	@echo "🛑 終了: Ctrl+C"
	@echo "================================================"
	. venv/bin/activate; \
	python -u run_with_debug.py

# テストモード
test: setup
	@echo "テストモード起動..."
	. venv/bin/activate; \
	python -m pytest tests/ -v || echo "No tests found"

# クリーンアップ
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "Cleanup completed"

# 環境情報表示
info:
	@echo "==== System Information ===="
	@echo "Python version:"
	@python --version 2>/dev/null || echo "Python not found"
	@echo ""
	@echo "Virtual environment:"
	@if [ -d "venv" ]; then echo "✓ venv exists"; else echo "✗ venv not found"; fi
	@echo ""
	@echo "Installed packages:"
	@. venv/bin/activate 2>/dev/null && pip list | grep -E "aiohttp|google-generativeai|asyncio" || echo "Packages not installed"
	@echo ""
	@echo "==== Project Structure ===="
	@ls -la | grep -E "main.py|requirements.txt|README.md"

# ヘルプ
help:
	@echo "==== GROST - Available Commands ===="
	@echo ""
	@echo "make init        - Python環境を初期化（初回のみ）"
	@echo "make setup       - 依存パッケージをインストール"
	@echo "make start       - システムを起動（STT入力待機）"
	@echo "make wait        - 待機モード（何もしない、ずっと待機）"
	@echo "make debug       - デバッグモード（ログ出力あり）"
	@echo "make web-debug   - Webクライアント付きデバッグモード 🌐"
	@echo "make test        - テスト実行"
	@echo "make clean       - キャッシュファイル削除"
	@echo "make info        - システム情報表示"
	@echo "make help        - このヘルプを表示"
	@echo ""
	@echo "💡 推奨: make web-debug でブラウザからテスト入力できます"
	@echo "make debug       - デバッグモードで起動"
	@echo "make test        - テストを実行"
	@echo "make clean       - キャッシュをクリーンアップ"
	@echo "make info        - システム情報を表示"
	@echo "make help        - このヘルプを表示"
	@echo ""
	@echo "==== Quick Start ===="
	@echo "1. make init      - 環境構築"
	@echo "2. make start     - システム起動"
	@echo ""

.PHONY: init setup start wait debug test clean info help