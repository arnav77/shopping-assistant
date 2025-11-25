from setuptools import setup, find_packages

setup(
    name="shopping-assistant",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "fastapi>=0.68.0",
        "uvicorn>=0.15.0",
        "python-dotenv>=0.19.0",
        "httpx>=0.23.0",
        "pydantic>=1.8.0",
        "faiss-cpu>=1.7.0",  # Use faiss-gpu if you have CUDA
        "numpy>=1.21.0",
        "langgraph>=0.0.1",
        "openai>=0.27.0",
        "python-jose[cryptography]>=3.3.0",  # For future auth
        "python-multipart>=0.0.5",  # For file uploads
    ],
    extras_require={
        "dev": [
            "pytest>=6.0.0",
            "black>=21.0",
            "isort>=5.0.0",
            "mypy>=0.910",
            "pylint>=2.0.0",
        ],
    },
    python_requires=">=3.8",
)
