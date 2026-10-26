import os


def hf_token():
    """HF_TOKEN from the environment, else from Kaggle secrets (IndicVoices-R and AI4Bharat models are gated)."""
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    from kaggle_secrets import UserSecretsClient
    return UserSecretsClient().get_secret("HF_TOKEN")
