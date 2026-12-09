# Local model serving

Supplementary placeholders for downloading a Hugging Face 4B instruction model and BGE-M3, serving them through OpenAI-compatible endpoints, and generating `application/.env` with the resulting local URLs and model names.

No scripts in this directory download or serve models yet. The application can use external endpoints without this directory.

Before implementation, choose the specific 4B model and serving backend, then document their requirements and commands here. Keep model weights in a local `models/` directory, which is ignored by Git.
