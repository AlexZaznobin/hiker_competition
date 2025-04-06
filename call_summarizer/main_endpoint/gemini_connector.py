import vertexai
from vertexai.generative_models import GenerativeModel
import os
from dotenv import load_dotenv, find_dotenv
from accounting import  Accountant
import json
def get_project_id(full_path):
    # Extract project_id from the credentials file
    with open(full_path, 'r') as f :
        credentials = json.load(f)
        return credentials.get('project_id')
class Gemini:
    def __init__(self, model_name="gemini-1.5-pro"):

        load_dotenv(find_dotenv())
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not current_folder in os.getenv("GOOGLE_APPLICATION_CREDENTIALS") :
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = current_folder + os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        project_id=get_project_id(os.environ["GOOGLE_APPLICATION_CREDENTIALS"] )
        vertexai.init(project=project_id, location="us-central1")
        self.model=GenerativeModel(model_name)
        self.model_name=model_name
        self.temperature=0
        self.generation_config= {
                "temperature" : self.temperature,
                'response_mime_type' : 'application/json'
            }
def process_gemini_json_output (gemini_excerpts_str) :
    gemini_excerpts_str_1 = gemini_excerpts_str.replace('\n', '')
    gemini_excerpts_str_1 = gemini_excerpts_str_1.replace('json', '')
    gemini_excerpts_str_1 = gemini_excerpts_str_1.replace('```', '')
    return  gemini_excerpts_str_1
class Call:
    def __init__(self, input_text):
        self.input_text = input_text
        self.input_tokens=0
        self.output_tokens=0
        self.price=0
        self.requests=[]
        self.gemini= Gemini()
        self.accountant = Accountant()
    def  _use_gemini_for_call(self, request):
        self.input_tokens = self.input_tokens + len(request)
        self.requests.append(request)
        response = self.gemini.model.generate_content(request + "DIALOG:\n"+ self.input_text,
                                                 generation_config=self.gemini.generation_config)
        gemini_result = response.candidates[0].content.parts[0].text
        self.output_tokens = self.output_tokens + len(gemini_result)
        self.accountant.make_entry_gemini(
            filename = self.input_text,
            input_tokens= len(request),
            output_tokens=len(gemini_result),
            model_name = self.gemini.model._model_name,
            task_type = 'text_generation'
        )
        return gemini_result

