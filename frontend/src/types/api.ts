export type Role = "student" | "librarian" | "admin";

export type User = {
  id: number;
  name: string;
  email: string;
  department: string;
  semester: number;
  role: Role;
  interests: string[];
};

export type Book = {
  id: number;
  title: string;
  author: string;
  isbn: string;
  publisher: string;
  genre: string;
  subject: string;
  keywords: string[];
  department: string;
  description: string;
  total_copies: number;
  available_copies: number;
  issued_copies: number;
  reserved_copies: number;
  popularity_score: number;
};

export type Recommendation = {
  book: Book;
  score: number;
  reason: string;
};

export type ChatResponse = {
  intent: string;
  provider: string;
  answer: string;
  books: Array<Book & { score?: number; reason: string }>;
  ebooks?: Array<{
    id: number;
    title: string;
    publisher: string;
    url: string;
    subscription_period: string;
    is_perpetual: boolean;
  }>;
  rag_context: Array<{ source: string; text: string; score: number }>;
  tools_used?: string[];
};


export type Author = {
  id: number;
  name: string;
  book_count: number;
};

export type Category = {
  id: number;
  name: string;
  department: string;
  book_count: number;
};

export type EResource = {
  id: number;
  title: string;
  publisher: string;
  url: string;
  subscription_period: string;
  contact_person: string;
  contact_email: string;
  contact_phone: string;
  is_perpetual: number;
};

