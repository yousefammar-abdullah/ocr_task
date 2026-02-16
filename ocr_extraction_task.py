import requests          
import os                
import time              
from PIL import Image    
import unicodedata       
from pyarabic.normalize import strip_tashkeel, strip_tatweel, normalize_spellerrors, normalize_lamalef
from io import StringIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from urllib.parse import urljoin
import tempfile
import glob


BASE_URL = "https://alocr-api.deep.sa"
UPLOAD_ENDPOINT = "/v1/ocr/upload"
JOB_ENDPOINT = "/v1/ocr/jobs/"
POLL_INTERVAL = 1
TIMEOUT = 120




def unmark_element(element, stream=None):
    if stream is None:
        stream = StringIO()
    if element.text:
        stream.write(element.text)
    for sub in element:
        unmark_element(sub, stream)
    if element.tail:
        stream.write(element.tail)
    return stream.getvalue()


def normalize_arabic_presentation_forms(text):
    normalized_text = unicodedata.normalize('NFKC', text)
    return normalized_text


def normalize_text(text):
    text = normalize_arabic_presentation_forms(text)
    text = strip_tashkeel(text)
    text = strip_tatweel(text)
    text = normalize_lamalef(text)
    text = normalize_spellerrors(text)
    text = " ".join([word.strip() for word in text.split()])
    return text


def generate_output_filename(image_path: str) -> str:
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    output_dir = os.path.dirname(image_path)
    
    pattern = os.path.join(output_dir, f"{base_name}_ocr_*.txt")
    existing_files = glob.glob(pattern)
    
    max_num = 0
    for file in existing_files:
        try:
            num_str = os.path.splitext(os.path.basename(file))[0].split('_')[-1]
            num = int(num_str)
            max_num = max(max_num, num)
        except (ValueError, IndexError):
            continue
    
    next_num = max_num + 1
    output_filename = f"{base_name}_ocr_{next_num:03d}.txt"
    
    return os.path.join(output_dir, output_filename)


class OCRMethod:
    def __init__(self, language: str):
        self.language = language

    def ocr(self, image_path: str) -> str:
        raise NotImplementedError


class DeepSAOCR(OCRMethod):
    def __init__(self, language: str = "ar"):
        super().__init__(language)
        self.base_url = BASE_URL
        self.upload_endpoint = UPLOAD_ENDPOINT
        self.job_endpoint = JOB_ENDPOINT
        self.poll_interval = POLL_INTERVAL
        self.timeout = TIMEOUT

    def convert_image_to_pdf(self, image_path: str) -> str:
        try:
            image = Image.open(image_path)
            
            temp_pdf = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
            pdf_path = temp_pdf.name
            temp_pdf.close()
            
            c = canvas.Canvas(pdf_path, pagesize=letter)
            
            img_width, img_height = image.size
            page_width, page_height = letter
            
            scale = min(page_width / img_width, page_height / img_height) * 0.9
            scaled_width = img_width * scale
            scaled_height = img_height * scale
            
            x = (page_width - scaled_width) / 2
            y = (page_height - scaled_height) / 2
            
            c.drawImage(image_path, x, y, scaled_width, scaled_height)
            c.save()
            
            return pdf_path
            
        except Exception as e:
            raise Exception(f"Error converting image to PDF: {e}")

    def upload_file(self, file_path: str) -> str:
        try:
            with open(file_path, 'rb') as file:
                files = {'file': (os.path.basename(file_path), file, 'application/pdf')}
                response = requests.post(
                    urljoin(self.base_url, self.upload_endpoint), 
                    files=files
                )
                
                if response.status_code != 200:
                    raise Exception(f"Upload failed with status code: {response.status_code}")
                
                response_data = response.json()
                token = response_data.get('token')
                
                if not token:
                    raise Exception("No token received from upload response")
                
                return token
                
        except Exception as e:
            raise Exception(f"Error uploading file: {e}")

    def poll_job_status(self, token: str) -> dict:
        start_time = time.time()
        
        while True:
            try:
                response = requests.get(
                    urljoin(self.base_url, self.job_endpoint + token)
                )
                
                if response.status_code == 200:
                    job_data = response.json()
                    status = job_data.get('status')
                    current_step = job_data.get('current_step', '')
                    
                    print(f"Status: {status}, Step: {current_step}")
                    
                    if status == 'done':
                        return job_data
                    elif status == 'error':
                        raise Exception(f"OCR processing failed: {status}")
                        
                elif time.time() - start_time > self.timeout:
                    raise Exception("Timeout reached while waiting for OCR completion")
                    
                time.sleep(self.poll_interval)
                
            except requests.exceptions.RequestException as e:
                raise Exception(f"Error polling job status: {e}")

    def extract_text_from_response(self, job_data: dict) -> str:
        pages = job_data.get("pages", [])
        
        all_text = ""
        for page in pages:
            text = page.get("text", "")
            all_text += text + "\n"
        
        normalized_text = normalize_text(all_text.strip())
        
        return normalized_text

    def save_text_output(self, text: str, output_path: str):
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(text)
            print(f"Text saved to: {output_path}")
        except Exception as e:
            raise Exception(f"Error saving text output: {e}")

    def ocr(self, image_path: str) -> str:
        try:
            if not image_path.lower().endswith('.pdf'):
                print("Converting image to PDF...")
                pdf_path = self.convert_image_to_pdf(image_path)
            else:
                pdf_path = image_path
            
            try:
                print("Uploading file for OCR processing...")
                token = self.upload_file(pdf_path)
                
                print("Waiting for OCR processing to complete...")
                job_data = self.poll_job_status(token)
                
                print("Extracting and normalizing text...")
                extracted_text = self.extract_text_from_response(job_data)
                
                # Generate unique output filename
                output_path = generate_output_filename(image_path)
                self.save_text_output(extracted_text, output_path)
                
                print("OCR processing completed successfully!")
                return extracted_text
                
            finally:
                if not image_path.lower().endswith('.pdf') and os.path.exists(pdf_path):
                    os.unlink(pdf_path)
                    
        except Exception as e:
            print(f"OCR processing failed: {e}")
            raise


if __name__ == "__main__":
    ocr_client = DeepSAOCR(language="ar")
    image_path = "tests/test_img.jpg" 
    
    try:
        extracted_text = ocr_client.ocr(image_path)
        print("Extracted text:")
        print(extracted_text)
    except Exception as e:
        print(f"Error: {e}")