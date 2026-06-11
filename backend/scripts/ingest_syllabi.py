import os
import sys
import glob
import re
import json

try:
    import fitz  # PyMuPDF
except ImportError:
    print("PyMuPDF not installed")
    sys.exit(1)

PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
BOOKS_DIR = os.path.join(PROJECT_ROOT, "Books")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "backend", "syllabus_cache.json")

def chunk_text(text, chunk_size=800):
    words = text.split()
    chunks = []
    current_chunk = []
    current_length = 0
    for word in words:
        current_length += len(word) + 1
        current_chunk.append(word)
        if current_length >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_length = 0
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks

def extract_metadata(filename):
    # E.g. 2023-Scheme-BE-CSE-3rd-Year_CBS_Syllabus_TENTATIVE-min.pdf
    # E.g. 2023-Scheme-MCA-1st-Year_CBS_Syllabus_compressed.pdf
    
    dept = None
    year = None
    
    # Check MCA
    mca_match = re.search(r"MCA-(\d)[a-z]{2}-Year", filename, re.IGNORECASE)
    if mca_match:
        dept = "mca"
        year = int(mca_match.group(1))
    else:
        # Check BE
        be_match = re.search(r"BE-([A-Za-z\-]+)-(\d)[a-z]{2}-Year", filename, re.IGNORECASE)
        if be_match:
            dept = be_match.group(1).lower()
            year = int(be_match.group(2))
            
    return dept, year

def main():
    if not os.path.exists(BOOKS_DIR):
        print(f"Books dir not found: {BOOKS_DIR}")
        return

    pdf_files = glob.glob(os.path.join(BOOKS_DIR, "*.pdf"))
    print(f"Found {len(pdf_files)} PDF files.")

    syllabus_db = {}

    for pdf_path in pdf_files:
        filename = os.path.basename(pdf_path)
        dept, year = extract_metadata(filename)
        
        if not dept or not year:
            print(f"Could not extract metadata from {filename}. Skipping.")
            continue
            
        print(f"Parsing {filename} (Dept: {dept}, Year: {year})...")
        
        # Map year to semesters
        if dept == "mca":
            semesters = [year * 2 - 1, year * 2] # 1->1,2; 2->3,4
        else:
            semesters = [year * 2 - 1, year * 2] # 1->1,2; 2->3,4; 3->5,6; 4->7,8
            
        if dept not in syllabus_db:
            syllabus_db[dept] = {}
            
        try:
            doc = fitz.open(pdf_path)
            full_text = ""
            for page in doc:
                full_text += page.get_text("text") + "\n"
            
            # Clean up excessive newlines
            full_text = re.sub(r'\n+', ' ', full_text)
            
            chunks = chunk_text(full_text)
            
            for sem in semesters:
                sem_str = str(sem)
                if sem_str not in syllabus_db[dept]:
                    syllabus_db[dept][sem_str] = []
                syllabus_db[dept][sem_str].extend(chunks)
                
        except Exception as e:
            print(f"Error parsing {pdf_path}: {e}")
            
    print(f"Saving {len(syllabus_db)} departments to cache...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(syllabus_db, f)
        
    print("Done!")

if __name__ == "__main__":
    main()
