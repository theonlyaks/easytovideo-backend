from beam import endpoint, Image, task_queue, Volume
from app.core.effects_ai import EffectsAI
import asyncio

VOLUME_PATH = "./etv-backend"  # Changed from relative path to absolute volume path

@endpoint(
    name="quickstart",
    cpu=1,
    memory="1Gi",
    image=Image().add_python_packages(["numpy"]),
)
def predict(**inputs):
    x = inputs.get("x", 256)
    return {"result": x**2}

@task_queue(
    name="effects_ai",
    cpu=4,
    gpu="A10G",
    memory=32,
    timeout=1200,
    volumes=[Volume(name="etv-backend", mount_path=VOLUME_PATH)],
    image=Image(
        python_version="python3.12",
        env_vars=[f"VOLUME_PATH={VOLUME_PATH}"],  # Set environment variable directly in Image
        python_packages=[
            "firebase-admin==6.6.0",
            "openai==1.59.7",
            "numpy==1.26.3",
            "python-dotenv==1.0.1",
            "fastapi==0.110.2",
            "uvicorn==0.29.0",
            "python-multipart==0.0.20",
            "moviepy==1.0.3",
            "elevenlabs==1.50.3",
            "pydantic-settings==2.1.0",
            "git+https://oauth2:<YOUR_GITLAB_TOKEN>@gitlab.com/easytovideo/etv-video-editor.git@v0.2.4",
            "pydantic==2.10.4",
            "protobuf==4.25.1",
            "opencv-python==4.9.0.80"
        ],
        commands=[
            "apt-get update",
            "apt-get install -y libgl1-mesa-glx libglib2.0-0",
            "apt-get install -y cmake",
            "apt-get install -y build-essential",
            "apt-get install -y ffmpeg libavcodec-extra libavformat-dev libavcodec-dev libavdevice-dev libavfilter-dev libavutil-dev libswscale-dev libswresample-dev"
        ]
    ),
)
def effects_ai(**inputs):
    print(f"Request received{inputs.get('projectId')}")
    effects = EffectsAI()
    # Run the async function in an event loop
    print(f"Request received{inputs.get('projectId')}")

    return asyncio.run(effects.process(inputs.get("projectId")))

