from google.cloud import aiplatform
import os

# Initialize Vertex AI
aiplatform.init(
    project=os.getenv("PROJECT_ID"),
    location="us-central1"
)

def analyze_threat(input_text: str):
    """
    Sends user input to a Vertex AI model and returns the response.
    This bypasses the agent preview module.
    """
    # Use the Gemini model directly
    model = aiplatform.TextModel.from_pretrained("gemini-1.5-pro")

    prediction = model.predict(
        input_text,
        temperature=0.2  # optional: adjust creativity
    )

    return prediction.text
