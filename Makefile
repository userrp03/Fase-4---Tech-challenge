PYTHON=python
.PHONY: gerar testes video audio anomalias completo eda
gerar:
	$(PYTHON) -m src.data_generation.sample_data
testes:
	$(PYTHON) -m pytest -q
video:
	$(PYTHON) -m src.pipeline.video_pipeline
audio:
	$(PYTHON) -m src.pipeline.audio_pipeline
anomalias:
	$(PYTHON) -m src.pipeline.anomaly_pipeline
completo:
	$(PYTHON) -m src.pipeline.full_pipeline
eda:
	jupyter nbconvert --execute --to notebook --inplace notebooks/eda_multimodal.ipynb
