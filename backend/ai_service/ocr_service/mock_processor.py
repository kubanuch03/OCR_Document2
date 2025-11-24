import time
import random

def extract_data_from_pdf_mock(file_path: str, document_type_code: str):
    """Имитирует работу OCR, возвращая моковые данные."""
    print(f"[*] Mock OCR: Processing {file_path} for type {document_type_code}...")
    time.sleep(random.randint(5, 10))

    if random.random() < 0.1: 
        raise ValueError("Mock OCR Error: Low confidence score")

    if document_type_code.lower() == 'inv':
        return {
            "invoice_number": f"INV-{random.randint(1000, 9999)}",
            "total_amount": round(random.uniform(100, 5000), 2),
            "company_name": random.choice(["ООО Ромашка", "ИП Васильев", "АО Вектор"]),
            "raw_text": "Это полный текст, извлеченный из инвойса..."
        }
    elif document_type_code.lower() == 'act':
        return {
            "act_number": f"ACT-{random.randint(100, 999)}",
            "service_name": "Консультационные услуги",
            "executor": "Иванов И.И.",
            "raw_text": "Это полный текст, извлеченный из акта..."
        }
    
    return {"error": "Unknown document type", "raw_text": "..."}