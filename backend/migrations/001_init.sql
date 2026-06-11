CREATE TABLE IF NOT EXISTS users (
  user_id SERIAL PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(160) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  department VARCHAR(80) DEFAULT 'CSE',
  semester INTEGER DEFAULT 1,
  role VARCHAR(30) DEFAULT 'student',
  interests TEXT DEFAULT '',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS authors (
  author_id SERIAL PRIMARY KEY,
  name VARCHAR(160) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
  category_id SERIAL PRIMARY KEY,
  name VARCHAR(80) UNIQUE NOT NULL,
  department VARCHAR(80) DEFAULT 'General'
);

CREATE TABLE IF NOT EXISTS e_resources (
  eresource_id SERIAL PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  publisher VARCHAR(120) DEFAULT '',
  url VARCHAR(255) NOT NULL,
  subscription_period VARCHAR(100) NOT NULL,
  contact_person VARCHAR(120) DEFAULT '',
  contact_email VARCHAR(120) DEFAULT '',
  contact_phone VARCHAR(80) DEFAULT '',
  is_perpetual INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS books (
  book_id SERIAL PRIMARY KEY,
  title VARCHAR(180) NOT NULL,
  author_id INTEGER REFERENCES authors(author_id) ON DELETE SET NULL,
  category_id INTEGER REFERENCES categories(category_id) ON DELETE SET NULL,
  isbn VARCHAR(100) UNIQUE,
  publisher VARCHAR(120) DEFAULT '',
  subject VARCHAR(120) NOT NULL,
  keywords TEXT DEFAULT '',
  department VARCHAR(80) DEFAULT 'CSE',
  description TEXT DEFAULT '',
  total_copies INTEGER DEFAULT 1,
  available_copies INTEGER DEFAULT 1,
  issued_copies INTEGER DEFAULT 0,
  reserved_copies INTEGER DEFAULT 0,
  popularity_score DOUBLE PRECISION DEFAULT 0
);


CREATE TABLE IF NOT EXISTS borrow_history (
  borrow_id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
  book_id INTEGER REFERENCES books(book_id) ON DELETE CASCADE,
  issue_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  return_date TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS ratings (
  rating_id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
  book_id INTEGER REFERENCES books(book_id) ON DELETE CASCADE,
  rating DOUBLE PRECISION NOT NULL,
  review TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS recommendations (
  recommendation_id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
  book_id INTEGER REFERENCES books(book_id) ON DELETE CASCADE,
  score DOUBLE PRECISION NOT NULL,
  reason TEXT DEFAULT '',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS favorites (
  id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
  book_id INTEGER REFERENCES books(book_id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reservations (
  reservation_id SERIAL PRIMARY KEY,
  user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
  book_id INTEGER REFERENCES books(book_id) ON DELETE CASCADE,
  status VARCHAR(30) DEFAULT 'active',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_books_search ON books(title, subject, department);
