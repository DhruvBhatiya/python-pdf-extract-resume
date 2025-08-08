from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import fitz  # PyMuPDF
import google.generativeai as genai
import json
import re

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure Gemini
genai.configure(api_key="AIzaSyB_6Gr_cJwXHylTeJSpLJ-U-uJga42VpmY")

# Extract text from PDF
def extract_text_from_pdf(file_bytes: bytes) -> str:
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        return "\n".join([page.get_text() for page in doc])

@app.post("/extract-resume")
async def extract_resume(file: UploadFile = File(...)):
    contents = await file.read()
    filename = file.filename.lower()

    try:
        if filename.endswith(".pdf"):
            text = extract_text_from_pdf(contents)
        elif filename.endswith(".txt"):
            text = contents.decode("utf-8")
        else:
            return JSONResponse(
                content={"error": "Unsupported file type. Only PDF and TXT allowed."},
                status_code=400
            )
    except Exception as e:
        return JSONResponse(
            content={"error": "File reading error", "details": str(e)},
            status_code=500
        )

    prompt = f"""
You are a resume data extractor.
From the following resume text, extract structured JSON with these fields:
- name: string
- email: string
- mobile: string
- summary: html code in ul li
- skills: array of strings
# - projects: array of objects with title, project_name and description 
- projects: array of objects with title, project_name, tools_used, description, duration and roles_and_responsibilities

Use empty values if not found.
Respond ONLY with a JSON object. Do not add any explanation or markdown.

Resume Text:
{text}
"""

    response = None
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)

        # Remove code block formatting from Gemini response
        cleaned_text = re.sub(r"```json|```", "", response.text).strip()

        extracted_data = json.loads(cleaned_text)

    except Exception as e:
        extracted_data = {
            "error": "Gemini processing error",
            "details": str(e),
            "raw": response.text if response else "No response"
        }

    return JSONResponse(content=extracted_data)
