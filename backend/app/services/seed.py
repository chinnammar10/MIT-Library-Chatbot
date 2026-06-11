import os
import hashlib
from datetime import datetime, timedelta, timezone
import pandas as pd
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Book, BorrowHistory, Rating, User, Author, Category, EResource

def get_file_path(filename: str) -> str | None:
    paths = [filename, os.path.join("..", filename)]
    for path in paths:
        if os.path.exists(path):
            return path
    return None

def get_or_create_author(db: Session, name: str) -> Author:
    author = db.query(Author).filter(Author.name == name).first()
    if not author:
        author = Author(name=name)
        db.add(author)
        db.flush()
    return author

def get_or_create_category(db: Session, name: str, department: str = "General") -> Category:
    category = db.query(Category).filter(Category.name == name).first()
    if not category:
        category = Category(name=name, department=department)
        db.add(category)
        db.flush()
    return category

def seed_database(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    print("Seeding users...")
    users = [
        User(name="Aarav Student", email="student@example.com", password_hash=hash_password("password123"), department="AIML", semester=6, role="student", interests="AI, ML, Python, DBMS"),
        User(name="Neha CSE", email="neha@example.com", password_hash=hash_password("password123"), department="CSE", semester=4, role="student", interests="Cyber Security, Networks, DBMS"),
        User(name="Library Admin", email="librarian@example.com", password_hash=hash_password("password123"), department="Library", semester=0, role="librarian", interests="Analytics"),
        User(name="System Admin", email="admin@example.com", password_hash=hash_password("password123"), department="Admin", semester=0, role="admin", interests="Governance"),
    ]
    db.add_all(users)
    db.flush()

    print("Seeding sample core books...")
    core_books_data = [
        {"title": "Artificial Intelligence: A Modern Approach", "author": "Stuart Russell", "isbn": "9780134610993", "publisher": "Pearson", "genre": "AI", "subject": "Artificial Intelligence", "keywords": "AI, search, agents, machine learning", "department": "AIML", "description": "A comprehensive AI textbook covering search, logic, probabilistic reasoning, and machine learning.", "total_copies": 8, "available_copies": 3, "issued_copies": 5, "reserved_copies": 1, "popularity_score": 9.8},
        {"title": "AI for Everyone", "author": "Andrew Ng", "isbn": "9780000000001", "publisher": "DeepLearning.AI", "genre": "AI", "subject": "Artificial Intelligence", "keywords": "beginner, AI, business, concepts", "department": "AIML", "description": "Beginner-friendly AI concepts for students starting their AI journey.", "total_copies": 6, "available_copies": 4, "issued_copies": 2, "reserved_copies": 0, "popularity_score": 8.6},
        {"title": "Introduction to Machine Learning with Python", "author": "Andreas Muller", "isbn": "9781449369415", "publisher": "O'Reilly", "genre": "Machine Learning", "subject": "Machine Learning", "keywords": "Python, ML, classification, regression", "department": "AIML", "description": "Practical machine learning using Python, scikit-learn, and real examples.", "total_copies": 7, "available_copies": 5, "issued_copies": 2, "reserved_copies": 1, "popularity_score": 9.3},
        {"title": "Deep Learning", "author": "Ian Goodfellow", "isbn": "9780262035613", "publisher": "MIT Press", "genre": "AI", "subject": "Deep Learning", "keywords": "neural networks, deep learning, optimization", "department": "AIML", "description": "Advanced deep learning theory and neural network foundations.", "total_copies": 10, "available_copies": 3, "issued_copies": 5, "reserved_copies": 2, "popularity_score": 9.7},
        {"title": "Database System Concepts", "author": "Abraham Silberschatz", "isbn": "9780078022159", "publisher": "McGraw Hill", "genre": "DBMS", "subject": "Database Management Systems", "keywords": "SQL, normalization, joins, transactions, exams", "department": "CSE", "description": "Core DBMS textbook covering normalization, SQL joins, indexing, transactions, and recovery.", "total_copies": 9, "available_copies": 6, "issued_copies": 3, "reserved_copies": 0, "popularity_score": 9.5},
        {"title": "Fundamentals of Database Systems", "author": "Ramez Elmasri", "isbn": "9780133970777", "publisher": "Pearson", "genre": "DBMS", "subject": "Database Management Systems", "keywords": "ER model, normalization, relational algebra, SQL", "department": "CSE", "description": "Detailed DBMS theory with strong coverage of ER modeling, normalization, and relational design.", "total_copies": 6, "available_copies": 2, "issued_copies": 4, "reserved_copies": 1, "popularity_score": 8.9},
        {"title": "Computer Security: Principles and Practice", "author": "William Stallings", "isbn": "9780134794105", "publisher": "Pearson", "genre": "Cyber Security", "subject": "Cyber Security", "keywords": "security, cryptography, networks, beginner", "department": "CSE", "description": "A structured introduction to cyber security, attacks, controls, and cryptography.", "total_copies": 5, "available_copies": 3, "issued_copies": 2, "reserved_copies": 0, "popularity_score": 8.4},
        {"title": "Atomic Habits", "author": "James Clear", "isbn": "9780735211292", "publisher": "Avery", "genre": "Self Help", "subject": "Personal Development", "keywords": "habits, productivity, behavior, goals", "department": "General", "description": "Practical framework for building better habits and improving daily systems.", "total_copies": 4, "available_copies": 2, "issued_copies": 2, "reserved_copies": 1, "popularity_score": 9.1},
        {"title": "Data Science Handbook", "author": "Jake VanderPlas", "isbn": "9781491912058", "publisher": "O'Reilly", "genre": "Data Science", "subject": "Data Science", "keywords": "Python, data analytics, pandas, visualization", "department": "AIML", "description": "Hands-on guide to Python data science tools and analytics workflows.", "total_copies": 5, "available_copies": 3, "issued_copies": 2, "reserved_copies": 0, "popularity_score": 8.8},
        {"title": "Introduction to Data Mining", "author": "Pang-Ning Tan", "isbn": "9780133128901", "publisher": "Pearson", "genre": "Data Science", "subject": "Data Mining", "keywords": "classification, clustering, association rules", "department": "AIML", "description": "Conceptual and practical data mining methods for analytics courses.", "total_copies": 5, "available_copies": 4, "issued_copies": 1, "reserved_copies": 0, "popularity_score": 8.2},
    ]

    core_books = []
    for item in core_books_data:
        author_obj = get_or_create_author(db, item["author"])
        category_obj = get_or_create_category(db, item["genre"], item["department"])
        b = Book(
            title=item["title"],
            isbn=item["isbn"],
            publisher=item["publisher"],
            subject=item["subject"],
            keywords=item["keywords"],
            department=item["department"],
            description=item["description"],
            total_copies=item["total_copies"],
            available_copies=item["available_copies"],
            issued_copies=item["issued_copies"],
            reserved_copies=item["reserved_copies"],
            popularity_score=item["popularity_score"],
            author_id=author_obj.id,
            category_id=category_obj.id
        )
        core_books.append(b)
    db.add_all(core_books)
    db.flush()

    # Load and parse ODS files
    mitm_file = get_file_path("Accession Register (MITM)-2025-26.ods")
    scst_file = get_file_path("Accession Register (SC_ST)-2025-26.ods")
    
    books_map = {}
    sources = []
    if mitm_file:
        sources.append((mitm_file, "Sheet1"))
        sources.append((mitm_file, "Sheet2"))
    if scst_file:
        sources.append((scst_file, "Sheet1"))
        
    if sources:
        print("Parsing ODS accession registers...")
        for file_path, sheet_name in sources:
            print(f"Reading {file_path} [{sheet_name}]...")
            df = pd.read_excel(file_path, sheet_name=sheet_name, engine='odf')
            
            # Clean string spaces
            for col in df.columns:
                if df[col].dtype == object:
                    df[col] = df[col].astype(str).str.strip()
                    
            for _, row in df.iterrows():
                title = row.get('Title')
                if not title or pd.isna(title) or str(title).lower() == 'nan':
                    continue
                    
                author = row.get('Author')
                if not author or pd.isna(author) or str(author).lower() == 'nan':
                    author = "Unknown Author"
                    
                isbn = row.get('ISBN')
                if not isbn or pd.isna(isbn) or str(isbn).lower() == 'nan':
                    isbn = ""
                    
                edition = row.get('Edition')
                if not edition or pd.isna(edition) or str(edition).lower() == 'nan':
                    edition = ""
                    
                publisher = row.get('Publisher')
                if not publisher or pd.isna(publisher) or str(publisher).lower() == 'nan':
                    publisher = "Unknown Publisher"
                    
                collection = row.get('Collection')
                if not collection or pd.isna(collection) or str(collection).lower() == 'nan':
                    collection = "General"
                    
                location = row.get('Location')
                if not location or pd.isna(location) or str(location).lower() == 'nan':
                    location = "General"
                    
                call_number = row.get('Call Number')
                if not call_number or pd.isna(call_number) or str(call_number).lower() == 'nan':
                    call_number = ""

                # Grouping key
                key = (title.lower(), author.lower())
                
                if key not in books_map:
                    books_map[key] = {
                        'title': title,
                        'author': author,
                        'isbn': isbn,
                        'publisher': publisher,
                        'genre': collection,
                        'subject': location,
                        'edition': edition,
                        'call_number': call_number,
                        'copies': 0
                    }
                
                books_map[key]['copies'] += 1
                if isbn and not books_map[key]['isbn']:
                    books_map[key]['isbn'] = isbn
                if edition and not books_map[key]['edition']:
                    books_map[key]['edition'] = edition
                if call_number and not books_map[key]['call_number']:
                    books_map[key]['call_number'] = call_number
                    
        # Add ODS books
        print(f"Adding {len(books_map)} unique register books to database...")
        register_books = []
        for key, info in books_map.items():
            # Clean fields
            isbn_val = info['isbn'] if info['isbn'] else None
            genre = info['genre']
            subject = info['subject']
            desc = f"Call Number: {info['call_number']}. Edition: {info['edition']}. Publisher: {info['publisher']}."
            copies = info['copies']
            pop_score = min(9.9, 5.0 + (copies * 0.1))
            
            author_obj = get_or_create_author(db, info['author'])
            category_obj = get_or_create_category(db, genre, genre)
            
            register_books.append(
                Book(
                    title=info['title'],
                    isbn=isbn_val,
                    publisher=info['publisher'],
                    subject=subject,
                    keywords=f"{genre}, {subject}, library, book",
                    department=genre,
                    description=desc,
                    total_copies=copies,
                    available_copies=copies,
                    issued_copies=0,
                    reserved_copies=0,
                    popularity_score=pop_score,
                    author_id=author_obj.id,
                    category_id=category_obj.id
                )
            )
        db.add_all(register_books)
        db.flush()

    # E-Resources from PDF (Consortium details)
    print("Adding VTU Consortium E-Resources & E-Books...")
    e_resources_tuples = [
        # (title, publisher, url, subscription_period, contact_person, contact_email, contact_phone, is_perpetual)
        # Subscription list:
        ("IEEE ASPP Journals & POP Conference Proceedings", "IEEE", "https://ieeexplore.ieee.org", "01-10-2025 to 30-06-2026", "Mr. Manjunath Rudrappa", "mrudrappa@ebsco.com", "9870200104", 0),
        ("Elsevier Science Direct e-Journals", "Elsevier", "https://www.sciencedirect.com", "23-05-2025 to 22-05-2026", "Pranav Shukla", "p.shukla.1@elsevier.com", "9810332529", 0),
        ("Springer Nature e-Journals", "Springer Nature", "https://link.springer.com", "01-06-2025 to 31-05-2026", "Rajaneesh Appayya", "rajaneesh@springer.com", "9900555516", 0),
        ("Taylor & Francis e-Journals", "Taylor & Francis", "https://www.tandfonline.com/", "01-09-2025 to 31-08-2026", "Rajesh Shetty", "rajesh.shetty@informa.com", "9818500210", 0),
        ("Emerald Publishing Management e-Journals", "Emerald Publishing", "https://www.emerald.com/insight/", "01-10-2025 to 30-09-2026", "S Vinay Kumar", "svkumar@emerald.com", "9916252539", 0),
        ("ICE e-Journals", "ICE", "https://www.emerald.com/insight/", "01-10-2025 to 30-09-2026", "S Vinay Kumar", "svkumar@emerald.com", "9916252539", 0),
        ("EBSCO Engineering Suite", "EBSCO", "https://search.ebscohost.com", "01-10-2025 to 30-09-2026", "Rekha Choyal", "rchoyal@ebsco.com", "8130995682", 0),
        ("Magzter Database", "Magzter", "https://library.magzter.com", "01-09-2025 to 31-08-2026", "Savam Talukdar", "sovam.talukdar@verse.in", "8102556806", 0),
        ("PACKT E-Books Subscribed", "PACKT", "https://learning.packt.com", "01-09-2025 to 31-08-2026", "Pravin Shet", "pravins@packt.com", "9987680770", 0),
        ("New Age International E-Books Subscribed", "New Age International", "https://digital.elib4u.com/", "Perpetual access from 01-09-2025", "Manish Gupta", "manish@newagepublishers.com", "9315905295", 0),
        ("Edsol Informatics E-Books Subscribed", "Edsol Informatics", "https://ebooks.edsolinformatics.com/", "Perpetual access from 01-09-2025", "Vikas Madan", "vikas@edsolinformatics.com", "9711175377", 0),
        ("Quiklrn Language Communication Lab", "Quiklrn", "https://home.quiklrn.com", "19-09-2025 to 18-09-2026", "Rajesh Shetty", "rajesh@quiklrn.com", "9845005732", 0),
        ("Quiklrn E-Books", "Quiklrn", "https://home.quiklrn.com", "19-09-2025 to 18-09-2026", "Rajesh Shetty", "rajesh@quiklrn.com", "9845005732", 0),
        ("IEEE Blended e-Learning Courses", "IEEE", "http://blendedlearning.ieee.org", "19-09-2025 to 18-09-2026", "Pramod Kumar P", "pramod.p@ieee.org", "9343071441", 0),
        ("PAT Technology Edutainer Courses", "PAT Technology", "https://vtu.edutainer.in/", "01-09-2025 to 31-08-2026", "Mr. Shrawan Tiwari", "info@edutainer.in", "9513399613", 0),
        ("DrillBit Plagiarism Detection Software", "DrillBit", "https://www.drillbitplagiarism.com", "12-05-2025 to 11-05-2026", "Mr. Jayanna", "jayanna.belavadi@drillbitplagiarism.com", "9739904021", 0),
        ("MAP Systems Technology Platform", "MAP Systems", "https://access.vtuconsortium.com", "18-11-2025 to 17-05-2027", "Mr. Somshekhar V Thalange", "somshekhar@maplibraryservices.com", "8600105949", 0),
        ("CELUS Analytics Software", "CELUS", "https://www.celus.net/", "01-10-2025 to 31-09-2026", "Amit Verma", "amit@umbrellapalm.in", "9999354563", 0),
        # Perpetual list:
        ("CBS Publishers E-Books (VTU Consortium)", "CBS Publishers", "https://www.eduport-global.com", "17-09-2024 to 16-09-2031", "G Anjaneyulu", "anji.ebooks@cbspd.com", "9908075875", 1),
        ("Cambridge University Press E-Books", "Cambridge University Press", "https://www.cambridge.org", "Perpetual access from September 2024", "Aiam Aftab", "Aftab.alam2@cambridge.org", "7795045801", 1),
        ("Cengage Learning E-Books", "Cengage Learning", "https://cengageindiaelibrary.ipublishcentral.net", "17-09-2024 to 16-09-2031", "Vishal Kumar Singh", "vishal.kumar@cengage.com", "8800001621", 1),
        ("BSP Books E-Books (VTU Consortium)", "BSP Books", "https://ebookstore.bspublications.net", "17-09-2024 to 16-09-2029", "Nikunjesh A Shah", "nikunjesh.shah@bspbooks.net", "8374105220", 1),
        ("Taylor & Francis Perpetual E-Books", "Taylor & Francis", "https://www.taylorfrancis.com", "Perpetual access from 2014", "Rajesh Shetty", "rajesh.shetty@informa.com", "9818500210", 1),
        ("Springer Perpetual E-Books (VTU Consortium)", "Springer", "https://link.springer.com", "Perpetual access from 2014", "Rajaneesh Appayya", "rajaneesh@springer.com", "9900555516", 1),
        ("PACKT E-Books (Perpetual VTU)", "PACKT", "https://learning.packt.com", "Perpetual access from 2019", "Pravin Shet", "pravins@packt.com", "9987680770", 1),
        ("New Age International Perpetual E-Books", "New Age International", "https://digital.elib4u.com/", "Perpetual access from 2019", "Manish Gupta", "manish@newagepublishers.com", "9315905295", 1),
        ("Elsevier Science Direct Perpetual E-Books", "Elsevier", "https://www.sciencedirect.com", "Perpetual access from 2019", "Pranav Shukla", "p.shukla.1@elsevier.com", "9810332529", 1)
    ]

    e_resources = []
    for title, publisher, url, subscription_period, contact_person, contact_email, contact_phone, is_perpetual in e_resources_tuples:
        eres = EResource(
            title=title,
            publisher=publisher,
            url=url,
            subscription_period=subscription_period,
            contact_person=contact_person,
            contact_email=contact_email,
            contact_phone=contact_phone,
            is_perpetual=is_perpetual
        )
        e_resources.append(eres)
    db.add_all(e_resources)
    db.flush()

    print("Adding sample interactions (borrows and ratings)...")
    db.add_all([
        BorrowHistory(user_id=users[0].id, book_id=core_books[0].id, issue_date=datetime.now(timezone.utc) - timedelta(days=30)),
        BorrowHistory(user_id=users[0].id, book_id=core_books[2].id, issue_date=datetime.now(timezone.utc) - timedelta(days=18)),
        BorrowHistory(user_id=users[1].id, book_id=core_books[4].id, issue_date=datetime.now(timezone.utc) - timedelta(days=15)),
        BorrowHistory(user_id=users[1].id, book_id=core_books[6].id, issue_date=datetime.now(timezone.utc) - timedelta(days=8)),
        Rating(user_id=users[0].id, book_id=core_books[0].id, rating=5, review="Excellent AI reference."),
        Rating(user_id=users[0].id, book_id=core_books[2].id, rating=5, review="Great practical ML examples."),
        Rating(user_id=users[1].id, book_id=core_books[4].id, rating=4.5, review="Useful for DBMS exams."),
    ])
    
    db.commit()
    print("Database seeding completed successfully!")
