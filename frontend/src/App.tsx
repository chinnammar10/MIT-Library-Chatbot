import { FormEvent, useEffect, useMemo, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { BarChart3, BookOpen, Bot, Heart, Library, LogOut, Mic, Moon, QrCode, Search, Send, Shield, Sun, UserCog, Globe, Users as UsersIcon, Tags } from "lucide-react";
import { api } from "./lib/api";
import { useAuth } from "./store/auth";
import type { Book, ChatResponse, Recommendation, Author, Category, EResource, Role } from "./types/api";


type View = "dashboard" | "chat" | "search" | "recommendations" | "history" | "manage" | "analytics" | "users" | "eresources" | "authors" | "categories";
type ChatMessage = { role: "user" | "assistant"; text: string; books?: ChatResponse["books"] };
type NavItem = { id: View; label: string; icon: any };

const navigationByRole: Record<Role, NavItem[]> = {
  student: [
    { id: "dashboard", label: "Dashboard", icon: Library },
    { id: "chat", label: "AI Chat", icon: Bot },
    { id: "search", label: "Search Books", icon: Search },
    { id: "recommendations", label: "Recommendations", icon: Heart },
    { id: "history", label: "Borrow History", icon: BookOpen },
    { id: "eresources", label: "E-Resources", icon: Globe },
    { id: "authors", label: "Authors", icon: UsersIcon },
    { id: "categories", label: "Categories", icon: Tags }
  ],
  librarian: [
    { id: "manage", label: "Manage Books", icon: UserCog },
    { id: "search", label: "Search Books", icon: Search },
    { id: "authors", label: "Authors", icon: UsersIcon },
    { id: "categories", label: "Categories", icon: Tags },
    { id: "analytics", label: "Library Analytics", icon: BarChart3 }
  ],
  admin: [
    { id: "analytics", label: "System Analytics", icon: BarChart3 },
    { id: "users", label: "Manage Users", icon: Shield }
  ]
};

const defaultViewByRole: Record<Role, View> = {
  student: "dashboard",
  librarian: "manage",
  admin: "analytics"
};

function AuthScreen() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [role, setRole] = useState<Role>("student");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    const form = new FormData(event.currentTarget);
    try {
      if (mode === "login") {
        await login(String(form.get("email")), String(form.get("password")), role);
      } else {
        const payload = {
          name: String(form.get("name")),
          email: String(form.get("email")),
          password: String(form.get("password")),
          role,
          ...(role === "student" && {
            department: String(form.get("department")),
            semester: Number(form.get("semester"))
          })
        };
        await register(payload);
      }
    } catch (err: any) {
      if (err.response?.status === 409) {
        setError("This email is already registered. Please click the 'Login' tab to sign in.");
      } else if (err.response?.status === 401) {
        setError("Invalid email or password.");
      } else if (err.response?.status === 403) {
        setError("The selected role does not match this account.");
      } else if (err.response?.status === 422) {
        setError("Please complete all required student details.");
      } else {
        setError("Unable to authenticate. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-visual">
        <Library size={58} />
        <h1>AI Library Recommendation System</h1>
        <p>Natural-language discovery, RAG-assisted study guidance, personalized ranking, and library analytics in one DBMS project.</p>
      </section>
      <form className="auth-panel" onSubmit={submit}>
        <div className="segmented">
          <button type="button" className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>Login</button>
          <button type="button" className={mode === "signup" ? "active" : ""} onClick={() => setMode("signup")}>Signup</button>
        </div>
        {mode === "signup" && <input name="name" placeholder="Name" required />}
        <input name="email" type="email" placeholder="Email" required />
        <input name="password" type="password" placeholder="Password" required />
        <select
          name="role"
          value={role}
          onChange={(event) => setRole(event.target.value as Role)}
          aria-label="Account role"
          required
        >
          <option value="student">Student</option>
          <option value="librarian">Librarian</option>
          <option value="admin">Administrator</option>
        </select>
        {mode === "signup" && role === "student" && (
          <>
            <input name="department" placeholder="Department" required />
            <input name="semester" type="number" min={1} max={8} placeholder="Semester (1-8)" required />
          </>
        )}
        {error && <p className="error">{error}</p>}
        <button className="primary" disabled={loading}>{loading ? "Please wait..." : mode === "login" ? "Login" : "Create account"}</button>
      </form>
    </main>
  );
}

function BookTile({ book, score }: { book: Book; score?: number }) {
  return (
    <motion.article 
      className="book-tile"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      whileHover={{ scale: 1.02 }}
    >
      <div>
        <span>{book.genre}</span>
        <h3>{book.title}</h3>
        <p>{book.author}</p>
      </div>
      <p className="desc">{book.description}</p>
      <motion.div 
        className="availability"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.1 }}
      >
        <div>
          <b>{book.available_copies}</b>
          <span>available</span>
        </div>
        <div>
          <b>{book.issued_copies}</b>
          <span>issued</span>
        </div>
        <div>
          <b>{book.reserved_copies}</b>
          <span>reserved</span>
        </div>
        {score !== undefined && (
          <div>
            <b>{Math.round(score * 100)}%</b>
            <span>match</span>
          </div>
        )}
      </motion.div>
    </motion.article>
  );
}

function AppShell() {
  const { user, logout } = useAuth();
  const role = user?.role || "student";
  const [view, setView] = useState<View>(() => defaultViewByRole[role]);
  const [dark, setDark] = useState(false);
  const visibleNav = navigationByRole[role];

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  useEffect(() => {
    if (!visibleNav.some((item) => item.id === view)) {
      setView(defaultViewByRole[role]);
    }
  }, [role, view, visibleNav]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><Library /><strong>LibAI</strong></div>
        <nav>
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return <button key={item.id} className={view === item.id ? "active" : ""} onClick={() => setView(item.id)} title={item.label}><Icon size={18} /><span>{item.label}</span></button>;
          })}
        </nav>
        <div className="side-actions">
          <button onClick={() => setDark((value) => !value)} title="Toggle dark mode">{dark ? <Sun size={18} /> : <Moon size={18} />}<span>Theme</span></button>
          <button onClick={logout} title="Logout"><LogOut size={18} /><span>Logout</span></button>
        </div>
      </aside>
      <main className="workspace">
        <header className="topbar">
          <div>
            <p>
              {role === "student"
                ? `${user?.department} | Semester ${user?.semester}`
                : role === "librarian"
                  ? "Library Operations"
                  : "System Administration"}
            </p>
            <h1>{view.replace("-", " ")}</h1>
          </div>
          <div className="profile">{user?.name}<span>{user?.role}</span></div>
        </header>
        <Content view={view} />
      </main>
    </div>
  );
}

function Content({ view }: { view: View }) {
  if (view === "chat") return <Chat />;
  if (view === "search") return <SearchBooks />;
  if (view === "eresources") return <EResourcesView />;
  if (view === "authors") return <AuthorsView />;
  if (view === "categories") return <CategoriesView />;
  if (view === "recommendations") return <Recommendations />;
  if (view === "manage") return <ManageBooks />;
  if (view === "analytics") return <Analytics />;
  if (view === "users") return <Users />;
  return <Dashboard mode={view} />;
}

function Dashboard({ mode }: { mode: View }) {
  const [data, setData] = useState<any>(null);
  useEffect(() => { api.get("/dashboard").then((res) => setData(res.data)); }, []);
  if (!data) return <div className="loading">📚 Loading your library dashboard...</div>;
  const stats = [
    { name: "Borrowed", value: data.stats.borrowed, icon: "📖" },
    { name: "Ratings", value: data.stats.ratings, icon: "⭐" },
    { name: "Favorites", value: data.stats.favorites, icon: "❤️" }
  ];
  if (mode === "history") {
    return (
      <motion.section 
        className="grid-list"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
      >
        {data.borrowing_history.map((book: Book) => (
          <BookTile key={book.id} book={book} />
        ))}
      </motion.section>
    );
  }
  return (
    <motion.section 
      className="dashboard" 
      initial={{ opacity: 0, y: 16 }} 
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <motion.div 
        className="stats"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.1, staggerChildren: 0.1 }}
      >
        {stats.map((item, idx) => (
          <motion.div 
            className="metric" 
            key={item.name}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: idx * 0.1, duration: 0.3 }}
            whileHover={{ y: -8 }}
          >
            <span>{item.icon} {item.name}</span>
            <strong>{item.value}</strong>
          </motion.div>
        ))}
      </motion.div>
      <motion.div 
        className="chart-panel"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3 }}
      >
        <h3 style={{ marginTop: 0, marginBottom: 20 }}>📊 Reading Activity</h3>
        <ResponsiveContainer width="100%" height={260}>
          <AreaChart data={stats}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e0e7ff" />
            <XAxis dataKey="name" stroke="#64748b" />
            <YAxis stroke="#64748b" allowDecimals={false} />
            <Tooltip contentStyle={{ backgroundColor: 'rgba(255,255,255,0.95)', border: '1px solid #e0e7ff', borderRadius: '8px' }} />
            <Area type="monotone" dataKey="value" stroke="#2563EB" fill="#2563eb" fillOpacity={0.15} strokeWidth={3} />
          </AreaChart>
        </ResponsiveContainer>
      </motion.div>
      <motion.div 
        className="grid-list"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.4, staggerChildren: 0.05 }}
      >
        {data.recommended.map((item: Recommendation) => (
          <BookTile key={item.book.id} book={item.book} score={item.score} />
        ))}
      </motion.div>
    </motion.section>
  );
}

function Chat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const conversationRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (conversationRef.current) {
      conversationRef.current.scrollTop = conversationRef.current.scrollHeight;
    }
  }, [messages]);

  async function send() {
    if (!input.trim()) return;
    const text = input.trim();
    setInput("");
    setMessages((items) => [...items, { role: "user", text }]);
    setLoading(true);
    try {
      const { data } = await api.post<ChatResponse>("/chat", { message: text });
      setMessages((items) => [...items, { role: "assistant", text: data.answer, books: data.books }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="chat-layout">
      <div className="conversation" ref={conversationRef}>
        {messages.map((message, index) => (
          <motion.div 
            key={index} 
            className={`bubble ${message.role}`}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            <p>{message.text}</p>
            {message.books && (
              <motion.div 
                className="mini-books"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.1, staggerChildren: 0.05 }}
              >
                {message.books.slice(0, 3).map((book) => (
                  <BookTile key={book.id} book={book} />
                ))}
              </motion.div>
            )}
          </motion.div>
        ))}
        {loading && (
          <motion.div 
            className="bubble assistant"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <p>🔍 Searching through the catalog...</p>
          </motion.div>
        )}
      </div>
      <motion.div 
        className="composer"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
      >
        <motion.button 
          title="Voice search"
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.95 }}
        >
          <Mic size={20} />
        </motion.button>
        <motion.button 
          title="QR book search"
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.95 }}
        >
          <QrCode size={20} />
        </motion.button>
        <input 
          value={input} 
          onChange={(event) => setInput(event.target.value)} 
          onKeyDown={(event) => event.key === "Enter" && send()} 
          placeholder="Ask for books, topics, availability, or exam help..." 
        />
        <motion.button 
          className="send" 
          onClick={send} 
          title="Send"
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          <Send size={20} />
        </motion.button>
      </motion.div>
    </section>
  );
}

function SearchBooks() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [books, setBooks] = useState<Book[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchBooks = (searchQuery: string, pageNum: number) => {
    setLoading(true);
    api.get<Book[]>("/books", { params: { q: searchQuery, page: pageNum, limit: 24 } })
      .then((res) => {
        setBooks(res.data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchBooks(q, page);
  }, [page]);

  const handleSearch = () => {
    setPage(1);
    fetchBooks(q, 1);
  };

  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      <motion.div 
        className="searchbar"
        whileFocus="focused"
        initial={{ y: 0 }}
      >
        <Search size={20} color="#64748b" />
        <input 
          value={q} 
          onChange={(event) => setQ(event.target.value)} 
          onKeyDown={(event) => event.key === "Enter" && handleSearch()}
          placeholder="🔍 Search by title, author, subject, ISBN..." 
        />
        <motion.button 
          onClick={handleSearch}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          Search
        </motion.button>
      </motion.div>
      
      {loading ? (
        <motion.div 
          className="loading"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          📚 Searching library catalog...
        </motion.div>
      ) : (
        <>
          <motion.div 
            className="grid-list"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
          >
            {books.length === 0 ? (
              <motion.div 
                className="notice" 
                style={{ gridColumn: "1 / -1" }}
                initial={{ scale: 0.9 }}
                animate={{ scale: 1 }}
              >
                📖 No books found. Try different keywords!
              </motion.div>
            ) : (
              books.map((book) => <BookTile key={book.id} book={book} />)
            )}
          </motion.div>
          
          <motion.div 
            style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: "16px", marginTop: "32px" }}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3 }}
          >
            <motion.button 
              className="primary" 
              disabled={page === 1} 
              onClick={() => setPage(p => Math.max(1, p - 1))}
              style={{ opacity: page === 1 ? 0.5 : 1 }}
              whileHover={{ scale: page === 1 ? 1 : 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              ← Previous
            </motion.button>
            <span style={{ fontWeight: "bold", fontSize: "1.1rem" }}>Page {page}</span>
            <motion.button 
              className="primary" 
              disabled={books.length < 24} 
              onClick={() => setPage(p => p + 1)}
              style={{ opacity: books.length < 24 ? 0.5 : 1 }}
              whileHover={{ scale: books.length < 24 ? 1 : 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              Next →
            </motion.button>
          </motion.div>
        </>
      )}
    </motion.section>
  );
}

function EResourcesView() {
  const [resources, setResources] = useState<EResource[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<EResource[]>("/eresources")
      .then((res) => {
        setResources(res.data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return resources;
    const term = search.toLowerCase();
    return resources.filter(r => 
      r.title.toLowerCase().includes(term) || 
      r.publisher.toLowerCase().includes(term) ||
      (r.contact_person && r.contact_person.toLowerCase().includes(term))
    );
  }, [resources, search]);

  if (loading) return <div className="loading">📡 Loading E-Resources...</div>;

  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      <motion.div className="searchbar">
        <Search size={20} color="#64748b" />
        <input 
          value={search} 
          onChange={(e) => setSearch(e.target.value)} 
          placeholder="Search databases, publishers, or contacts..." 
        />
      </motion.div>
      <motion.div 
        className="grid-list"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
      >
        {filtered.map((r) => (
          <motion.article 
            className="book-tile" 
            key={r.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ scale: 1.02 }}
            style={{ minHeight: "220px", display: "flex", flexDirection: "column", justifyContent: "space-between" }}
          >
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
                <motion.span 
                  style={{ 
                    background: r.is_perpetual ? "#10B981" : "#3B82F6", 
                    color: "white", 
                    padding: "4px 12px", 
                    borderRadius: "20px", 
                    fontSize: "0.75rem",
                    fontWeight: "bold",
                    textTransform: "uppercase",
                    letterSpacing: "0.5px"
                  }}
                >
                  {r.is_perpetual ? "🔗 Perpetual" : "📅 Subscription"}
                </motion.span>
                <span style={{ color: "#64748B", fontSize: "0.8rem", fontWeight: 600 }}>📚 {r.publisher}</span>
              </div>
              <h3 style={{ fontSize: "1.15rem", fontWeight: "bold", margin: "8px 0 10px", lineHeight: 1.3 }}>{r.title}</h3>
              <p style={{ fontSize: "0.85rem", color: "#64748B", margin: "0 0 12px", fontWeight: 500 }}>
                📅 <b>Period:</b> {r.subscription_period}
              </p>
            </div>
            
            <div style={{ borderTop: "1px solid rgba(148,163,184,0.15)", paddingTop: "14px", marginTop: "12px" }}>
              <div style={{ fontSize: "0.8rem", color: "#475569", marginBottom: "10px" }}>
                👤 <b>{r.contact_person}</b>
                {r.contact_email && <div style={{ fontSize: "0.75rem", color: "#64748B", marginTop: 4 }}>📧 {r.contact_email}</div>}
                {r.contact_phone && <div style={{ fontSize: "0.75rem", color: "#64748B" }}>📞 {r.contact_phone}</div>}
              </div>
              <motion.a 
                href={r.url} 
                target="_blank" 
                rel="noreferrer" 
                className="primary" 
                style={{ 
                  display: "block", 
                  textAlign: "center", 
                  textDecoration: "none", 
                  fontSize: "0.9rem",
                  padding: "10px",
                  borderRadius: "8px"
                }}
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                🌐 Access E-Resource
              </motion.a>
            </div>
          </motion.article>
        ))}
      </motion.div>
    </motion.section>
  );
}

function AuthorsView() {
  const [authors, setAuthors] = useState<Author[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [selectedAuthor, setSelectedAuthor] = useState<Author | null>(null);
  const [authorBooks, setAuthorBooks] = useState<Book[]>([]);
  const [booksLoading, setBooksLoading] = useState(false);

  useEffect(() => {
    api.get<Author[]>("/authors")
      .then((res) => {
        setAuthors(res.data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return authors;
    return authors.filter(a => a.name.toLowerCase().includes(search.toLowerCase()));
  }, [authors, search]);

  async function selectAuthor(author: Author) {
    setSelectedAuthor(author);
    setBooksLoading(true);
    try {
      const res = await api.get<Book[]>("/books", { params: { author_id: author.id, limit: 100 } });
      setAuthorBooks(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setBooksLoading(false);
    }
  }

  if (loading) return <div className="loading">📖 Loading Authors directory...</div>;

  if (selectedAuthor) {
    return (
      <motion.section
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.3 }}
      >
        <motion.button 
          className="primary" 
          onClick={() => setSelectedAuthor(null)} 
          style={{ marginBottom: "24px" }}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          ⬅️ Back to Authors
        </motion.button>
        <motion.div 
          style={{ marginBottom: "24px" }}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h2 style={{ marginBottom: 4, fontSize: "1.8rem" }}>📚 {selectedAuthor.name}</h2>
          <p style={{ color: "#64748B", fontWeight: 500 }}>Total books in catalog: <strong>{selectedAuthor.book_count}</strong></p>
        </motion.div>
        {booksLoading ? (
          <div className="loading">📚 Loading books...</div>
        ) : (
          <motion.div 
            className="grid-list"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
          >
            {authorBooks.map((book) => <BookTile key={book.id} book={book} />)}
          </motion.div>
        )}
      </motion.section>
    );
  }

  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      <motion.div className="searchbar">
        <Search size={20} color="#64748b" />
        <input 
          value={search} 
          onChange={(e) => setSearch(e.target.value)} 
          placeholder="🔍 Search authors by name..." 
        />
      </motion.div>
      <motion.div 
        className="grid-list"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
      >
        {filtered.map((a) => (
          <motion.article 
            className="book-tile" 
            key={a.id} 
            onClick={() => selectAuthor(a)}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ scale: 1.02 }}
            style={{ cursor: "pointer", minHeight: "140px", justifyContent: "center", alignItems: "center", textAlign: "center" }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <h3 style={{ fontSize: "1.3rem", margin: 0, fontWeight: 700 }}>👤 {a.name}</h3>
              <motion.p 
                style={{ color: "#2563EB", fontWeight: "bold", fontSize: "1.1rem", margin: 0 }}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.1 }}
              >
                📖 {a.book_count} Books
              </motion.p>
            </div>
          </motion.article>
        ))}
      </motion.div>
    </motion.section>
  );
}

function CategoriesView() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState<Category | null>(null);
  const [categoryBooks, setCategoryBooks] = useState<Book[]>([]);
  const [booksLoading, setBooksLoading] = useState(false);

  useEffect(() => {
    api.get<Category[]>("/categories")
      .then((res) => {
        setCategories(res.data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return categories;
    const term = search.toLowerCase();
    return categories.filter(c => 
      c.name.toLowerCase().includes(term) || 
      c.department.toLowerCase().includes(term)
    );
  }, [categories, search]);

  async function selectCategory(cat: Category) {
    setSelectedCategory(cat);
    setBooksLoading(true);
    try {
      const res = await api.get<Book[]>("/books", { params: { category_id: cat.id, limit: 100 } });
      setCategoryBooks(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setBooksLoading(false);
    }
  }

  if (loading) return <div className="loading">📚 Loading Categories...</div>;

  if (selectedCategory) {
    return (
      <motion.section
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.3 }}
      >
        <motion.button 
          className="primary" 
          onClick={() => setSelectedCategory(null)} 
          style={{ marginBottom: "24px" }}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          ⬅️ Back to Categories
        </motion.button>
        <motion.div 
          style={{ marginBottom: "24px" }}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h2 style={{ marginBottom: 4, fontSize: "1.8rem" }}>📚 {selectedCategory.name}</h2>
          <p style={{ color: "#64748B", fontWeight: 500 }}>
            Department: <strong>{selectedCategory.department}</strong> · Books: <strong>{selectedCategory.book_count}</strong>
          </p>
        </motion.div>
        {booksLoading ? (
          <div className="loading">📚 Loading books...</div>
        ) : (
          <motion.div 
            className="grid-list"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
          >
            {categoryBooks.map((book) => <BookTile key={book.id} book={book} />)}
          </motion.div>
        )}
      </motion.section>
    );
  }

  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      <motion.div className="searchbar">
        <Search size={20} color="#64748b" />
        <input 
          value={search} 
          onChange={(e) => setSearch(e.target.value)} 
          placeholder="🔍 Search categories or departments..." 
        />
      </motion.div>
      <motion.div 
        className="grid-list"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
      >
        {filtered.map((c) => (
          <motion.article 
            className="book-tile" 
            key={c.id} 
            onClick={() => selectCategory(c)}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ scale: 1.02 }}
            style={{ cursor: "pointer", minHeight: "160px", justifyContent: "space-between" }}
          >
            <div>
              <span style={{ fontSize: "0.75rem", background: "#E2E8F0", color: "#475569", padding: "4px 8px", borderRadius: "6px", fontWeight: 600 }}>
                🏫 {c.department}
              </span>
              <h3 style={{ fontSize: "1.3rem", marginTop: "14px", fontWeight: 700 }}>📚 {c.name}</h3>
            </div>
            <motion.p 
              style={{ color: "#10B981", fontWeight: "bold", fontSize: "1.05rem", margin: 0 }}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.1 }}
            >
              📖 {c.book_count} Books
            </motion.p>
          </motion.article>
        ))}
      </motion.div>
    </motion.section>
  );
}


function Recommendations() {
  const { user } = useAuth();
  const [items, setItems] = useState<Recommendation[]>([]);
  useEffect(() => { if (user) api.get(`/recommendations/${user.id}`).then((res) => setItems(res.data)); }, [user]);
  return (
    <motion.section 
      className="grid-list"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ staggerChildren: 0.05, delayChildren: 0.1 }}
    >
      {items.map((item) => (
        <BookTile key={item.book.id} book={item.book} score={item.score} />
      ))}
    </motion.section>
  );
}

function ManageBooks() {
  const [books, setBooks] = useState<Book[]>([]);
  const [search, setSearch] = useState("");
  const [editingBook, setEditingBook] = useState<Partial<Book> | null>(null);

  const refresh = () => api.get("/books").then((res) => setBooks(res.data));
  useEffect(() => {
    void refresh();
  }, []);

  const filteredBooks = books.filter(b => 
    b.title.toLowerCase().includes(search.toLowerCase()) || 
    b.author.toLowerCase().includes(search.toLowerCase()) ||
    (b.isbn || "").toLowerCase().includes(search.toLowerCase())
  );

  async function handleDelete(id: number) {
    if (window.confirm("Are you sure you want to delete this book?")) {
      await api.delete(`/books/${id}`);
      refresh();
    }
  }

  return (
    <section className="manage-books-view">
      <div className="manage-header" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 20 }}>
         <input 
            type="search" 
            placeholder="Search library inventory by title, author or ISBN..." 
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ padding: '10px 16px', borderRadius: 8, border: '1px solid #cbd5e1', width: '350px' }}
         />
         {!editingBook && <button onClick={() => setEditingBook({})} style={{ padding: '10px 20px', borderRadius: 8, background: '#2563EB', color: 'white', border: 'none', cursor: 'pointer', fontWeight: 'bold' }}>+ Add New Book</button>}
      </div>

      {editingBook ? (
        <motion.form 
          initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}
          className="book-form" 
          onSubmit={async (event) => {
            event.preventDefault();
            const formElement = event.currentTarget;
            const form = new FormData(formElement);
            
            const payload = {
              title: form.get("title"), author: form.get("author"), isbn: form.get("isbn"), publisher: form.get("publisher"),
              genre: form.get("genre"), subject: form.get("subject"), keywords: String(form.get("keywords")).split(","),
              department: form.get("department"), description: form.get("description"), total_copies: Number(form.get("copies")),
              available_copies: Number(form.get("copies")), issued_copies: editingBook.id ? editingBook.issued_copies : 0, reserved_copies: editingBook.id ? editingBook.reserved_copies : 0
            };

            if (editingBook.id) {
               await api.put(`/books/${editingBook.id}`, payload);
            } else {
               await api.post("/books", payload);
            }
            
            setEditingBook(null);
            refresh();
          }}
        >
          <h3>{editingBook.id ? "✏️ Edit Book" : "📚 Add New Book"}</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            {["title", "author", "isbn", "publisher", "genre", "subject", "keywords", "department", "description"].map((name) => (
              <input 
                key={name} 
                name={name} 
                placeholder={name.charAt(0).toUpperCase() + name.slice(1)} 
                required={name !== "publisher" && name !== "description"} 
                defaultValue={(editingBook as any)[name] || ""}
              />
            ))}
            <input name="copies" type="number" placeholder="Total Copies" defaultValue={editingBook.id ? editingBook.total_copies : 1} min={1} required />
          </div>
          <div style={{ display: 'flex', gap: '10px', marginTop: 16 }}>
             <button type="submit" style={{ flex: 1, background: '#10B981', padding: '12px', color: 'white', border: 'none', borderRadius: 8, cursor: 'pointer', fontWeight: 'bold' }}>Save Book</button>
             <button type="button" onClick={() => setEditingBook(null)} style={{ flex: 1, background: '#64748B', padding: '12px', color: 'white', border: 'none', borderRadius: 8, cursor: 'pointer', fontWeight: 'bold' }}>Cancel</button>
          </div>
        </motion.form>
      ) : (
        <div className="table-container" style={{ overflowX: 'auto', background: 'white', borderRadius: 12, boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)', border: '1px solid #e2e8f0' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '2px solid #e2e8f0' }}>
                <th style={{ padding: '12px 16px', color: '#475569', fontSize: '0.85rem', textTransform: 'uppercase' }}>Title</th>
                <th style={{ padding: '12px 16px', color: '#475569', fontSize: '0.85rem', textTransform: 'uppercase' }}>Author</th>
                <th style={{ padding: '12px 16px', color: '#475569', fontSize: '0.85rem', textTransform: 'uppercase' }}>ISBN</th>
                <th style={{ padding: '12px 16px', color: '#475569', fontSize: '0.85rem', textTransform: 'uppercase' }}>Dept</th>
                <th style={{ padding: '12px 16px', color: '#475569', fontSize: '0.85rem', textTransform: 'uppercase' }}>Copies</th>
                <th style={{ padding: '12px 16px', color: '#475569', fontSize: '0.85rem', textTransform: 'uppercase', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredBooks.map((book) => (
                <tr key={book.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#1e293b' }}>{book.title}</td>
                  <td style={{ padding: '12px 16px', color: '#64748b' }}>{book.author}</td>
                  <td style={{ padding: '12px 16px', color: '#64748b', fontSize: '0.9em' }}>{book.isbn}</td>
                  <td style={{ padding: '12px 16px', color: '#64748b' }}>{book.department}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{ fontWeight: 'bold', color: book.available_copies === 0 ? '#ef4444' : '#10b981' }}>{book.available_copies}</span> <span style={{color: '#94a3b8'}}>/ {book.total_copies}</span>
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'right', whiteSpace: 'nowrap' }}>
                    <button onClick={() => setEditingBook(book)} style={{ marginRight: 8, padding: '6px 12px', borderRadius: 6, background: '#e0e7ff', color: '#4f46e5', border: 'none', cursor: 'pointer', fontWeight: 600, fontSize: '0.85rem' }}>Edit</button>
                    <button onClick={() => handleDelete(book.id)} style={{ padding: '6px 12px', borderRadius: 6, background: '#fee2e2', color: '#ef4444', border: 'none', cursor: 'pointer', fontWeight: 600, fontSize: '0.85rem' }}>Delete</button>
                  </td>
                </tr>
              ))}
              {filteredBooks.length === 0 && (
                <tr>
                  <td colSpan={6} style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>No books found in inventory. Try modifying your search.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function Analytics() {
  const [data, setData] = useState<any>(null);
  useEffect(() => { api.get("/analytics").then((res) => setData(res.data)); }, []);
  if (!data) return <div className="loading">📊 Loading library analytics...</div>;
  return (
    <motion.section 
      className="analytics-grid"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ staggerChildren: 0.2 }}
    >
      <motion.div 
        className="chart-panel"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <h3 style={{ marginTop: 0, marginBottom: 20 }}>📚 Most Borrowed Books</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data.most_borrowed}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e0e7ff" />
            <XAxis dataKey="title" hide />
            <YAxis stroke="#64748b" />
            <Tooltip contentStyle={{ backgroundColor: 'rgba(255,255,255,0.95)', border: '1px solid #e0e7ff', borderRadius: '8px' }} />
            <Bar dataKey="count" fill="#2563EB" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </motion.div>
      <motion.div 
        className="chart-panel"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
      >
        <h3 style={{ marginTop: 0, marginBottom: 20 }}>🏢 Department Usage</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data.department_usage}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e0e7ff" />
            <XAxis dataKey="department" stroke="#64748b" />
            <YAxis stroke="#64748b" />
            <Tooltip contentStyle={{ backgroundColor: 'rgba(255,255,255,0.95)', border: '1px solid #e0e7ff', borderRadius: '8px' }} />
            <Bar dataKey="count" fill="#10B981" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </motion.div>
    </motion.section>
  );
}

function Users() {
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/users")
      .then((res) => { setUsers(res.data); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  if (loading) return <div className="loading">👥 Loading users...</div>;

  return (
    <section>
      <div className="grid-list">
        {users.map(u => (
          <motion.div 
            key={u.id} 
            className="book-tile" 
            style={{ minHeight: '120px' }}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <h3 style={{ margin: 0 }}>👤 {u.name}</h3>
            <p style={{ margin: "4px 0" }}>📧 {u.email}</p>
            <div style={{ marginTop: 12, display: 'flex', gap: 10 }}>
              <span style={{ background: '#e0e7ff', color: '#1e40af', padding: '4px 8px', borderRadius: 6 }}>🛡️ {u.role}</span>
              <span style={{ background: '#f1f5f9', color: '#475569', padding: '4px 8px', borderRadius: 6 }}>🏫 {u.department}</span>
            </div>
          </motion.div>
        ))}
      </div>
    </section>
  );
}

export default function App() {
  const { user } = useAuth();
  return user ? <AppShell /> : <AuthScreen />;
}
