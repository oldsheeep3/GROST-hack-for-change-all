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