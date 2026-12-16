.PHONY: data dev dev-backend dev-frontend test smoke band band-test

data:
	uv run --project backend python data/generator/generate_paykaro.py

dev-backend:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

dev:
	@echo "Run 'make dev-backend' and 'make dev-frontend' in separate terminals, or 'docker compose up --build'"

test:
	cd backend && uv run pytest -v

smoke:
	cd backend && uv run python -m app.scripts.smoke_memory

band:
	uv run --project band python -m band.run_crew

band-test:
	cd backend && uv run pytest -v tests/test_band_crew.py
