import os

# Exact model versions (Hugging Face commit hashes) the frozen evaluator loads; listed in freeze.txt.
# They are the versions our dev numbers and test-set outputs were produced with.
REVISIONS = {
    "facebook/mms-1b-all": "3d33597edbdaaba14a8e858e2c8caa76e3cec0cd",
    "openai/whisper-large-v3": "06f233fe06e710322aca913c1bc4249a0d71fce1",
    "microsoft/wavlm-base-plus-sv": "feb593a6c23c1cc3d9510425c29b0a14d2b07b1e",
    "speechbrain/spkrec-ecapa-voxceleb": "0f99f2d0ebe89ac095bcc5903c4dd8f72b367286",
    "ai4bharat/indic-conformer-600m-multilingual": "2a77d305038dfc502fd9464e7d028b90381976cb",  # gated, MIT
}


def hf_token():
    """HF_TOKEN from the environment, else from Kaggle secrets (IndicVoices-R and AI4Bharat models are gated)."""
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    from kaggle_secrets import UserSecretsClient
    return UserSecretsClient().get_secret("HF_TOKEN")
