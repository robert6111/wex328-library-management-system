const API_BASE = "/api";
let token = localStorage.getItem("library_token") || "";
let currentUser = null;

function authHeaders() {
    return token ? { "Authorization": `Bearer ${token}` } : {};
}

function formatError(data) {
    if (!data) return "Request failed.";
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
        return data.detail.map((item) => item.msg || JSON.stringify(item)).join(", ");
    }
    if (data.detail && typeof data.detail === "object") return JSON.stringify(data.detail);
    if (data.message) return data.message;
    return "Request failed.";
}

async function request(path, options = {}) {
    const isFormData = options.body instanceof FormData;
    const headers = {
        ...(isFormData ? {} : { "Content-Type": "application/json" }),
        ...(options.headers || {}),
    };

    const response = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers,
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(formatError(data));
    }
    return data;
}

function setMessage(id, text, type = "") {
    const element = document.getElementById(id);
    if (!element) return;
    element.textContent = text || "";
    element.className = `message ${type}`.trim();
}

function showAuth() {
    document.getElementById("authSection").classList.remove("hidden");
    document.getElementById("appSection").classList.add("hidden");
}

function showApp() {
    document.getElementById("authSection").classList.add("hidden");
    document.getElementById("appSection").classList.remove("hidden");
}

function updateRoleView() {
    const isStaff = currentUser && ["administrator", "librarian"].includes(currentUser.role);
    document.querySelectorAll(".staffOnly").forEach((section) => {
        section.style.display = isStaff ? "block" : "none";
    });

    const userInfo = document.getElementById("userInfo");
    if (currentUser && userInfo) {
        userInfo.textContent = `${currentUser.full_name} (${currentUser.role}) - ${currentUser.email}`;
    }
}

async function loadCurrentUser() {
    currentUser = await request("/users/me", { headers: authHeaders() });
    updateRoleView();
}

async function login() {
    try {
        setMessage("loginMessage", "Logging in...");
        const email = document.getElementById("loginEmail").value.trim();
        const password = document.getElementById("loginPassword").value;
        const data = await request("/auth/login", {
            method: "POST",
            body: JSON.stringify({ email, password }),
        });
        token = data.access_token;
        localStorage.setItem("library_token", token);
        setMessage("loginMessage", "Login successful.", "success");
        showApp();
        await loadCurrentUser();
        await loadBooks();
        document.getElementById("appSection").scrollIntoView({ behavior: "smooth" });
    } catch (error) {
        setMessage("loginMessage", error.message, "error");
    }
}

function logout() {
    token = "";
    currentUser = null;
    localStorage.removeItem("library_token");
    setMessage("loginMessage", "Logged out.", "success");
    showAuth();
}

async function registerStudent() {
    try {
        setMessage("registerMessage", "Registering...");
        const full_name = document.getElementById("regName").value.trim();
        const email = document.getElementById("regEmail").value.trim();
        const password = document.getElementById("regPassword").value;
        await request("/auth/register", {
            method: "POST",
            body: JSON.stringify({ full_name, email, password }),
        });
        setMessage("registerMessage", "Registration successful. You can login now.", "success");
        document.getElementById("loginEmail").value = email;
        document.getElementById("loginPassword").value = "";
    } catch (error) {
        setMessage("registerMessage", error.message, "error");
    }
}

async function loadBooks() {
    try {
        const search = document.getElementById("searchText")?.value || "";
        const params = new URLSearchParams();
        if (search) params.set("search", search);
        const books = await request(`/books?${params.toString()}`);
        const container = document.getElementById("books");
        container.innerHTML = "";

        if (!books.length) {
            container.innerHTML = '<p class="empty">No books found. Import books or add a new book.</p>';
            return;
        }

        books.forEach((book) => {
            const div = document.createElement("div");
            div.className = "book";
            div.innerHTML = `
                <h3>${book.title}</h3>
                <p><b>ISBN:</b> ${book.isbn}</p>
                <p><b>Author:</b> ${book.author || "Unknown"} | <b>Publisher:</b> ${book.publisher || "Unknown"}</p>
                <p><b>Year:</b> ${book.publication_year || "N/A"} | <b>Available:</b> ${book.available_copies}/${book.total_copies}</p>
                <p><b>Status:</b> ${book.availability_status}</p>
                <button onclick="borrowBook('${book.isbn.replace(/'/g, "\\'")}')">Borrow</button>
                <button class="secondary" onclick="reserveBook('${book.isbn.replace(/'/g, "\\'")}')">Reserve</button>
            `;
            container.appendChild(div);
        });
    } catch (error) {
        setMessage("bookMessage", error.message, "error");
    }
}

async function importBooks() {
    const fileInput = document.getElementById("importFile");
    const button = document.getElementById("importButton");

    if (!fileInput.files.length) {
        setMessage("importMessage", "Please choose a CSV or Excel file first.", "error");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    try {
        button.disabled = true;
        setMessage("importMessage", "Importing books. Please wait...");
        const data = await request("/books/import", {
            method: "POST",
            headers: authHeaders(),
            body: formData,
        });
        setMessage(
            "importMessage",
            `${data.message}. Inserted: ${data.inserted}, Updated: ${data.updated}, Skipped: ${data.skipped}, Clean rows: ${data.clean_rows}.`,
            "success"
        );
        await loadBooks();
    } catch (error) {
        setMessage("importMessage", error.message, "error");
    } finally {
        button.disabled = false;
    }
}

async function addBook() {
    try {
        setMessage("addBookMessage", "Saving book...");
        const payload = {
            isbn: document.getElementById("newIsbn").value.trim(),
            title: document.getElementById("newTitle").value.trim(),
            author: document.getElementById("newAuthor").value.trim() || null,
            publisher: document.getElementById("newPublisher").value.trim() || null,
            publication_year: Number(document.getElementById("newYear").value) || null,
            total_copies: Number(document.getElementById("newCopies").value) || 1,
        };
        await request("/books", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        setMessage("addBookMessage", "Book added successfully.", "success");
        document.getElementById("newIsbn").value = "";
        document.getElementById("newTitle").value = "";
        document.getElementById("newAuthor").value = "";
        document.getElementById("newPublisher").value = "";
        document.getElementById("newYear").value = "";
        document.getElementById("newCopies").value = "1";
        await loadBooks();
    } catch (error) {
        setMessage("addBookMessage", error.message, "error");
    }
}

async function borrowBook(isbn) {
    try {
        await request("/borrow", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ isbn }),
        });
        alert("Book borrowed successfully.");
        await loadBooks();
    } catch (error) {
        alert(error.message);
    }
}

async function reserveBook(isbn) {
    try {
        await request("/reservations", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ isbn }),
        });
        alert("Reservation created successfully.");
    } catch (error) {
        alert(error.message);
    }
}

async function returnBook(transactionId) {
    try {
        await request("/return", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ transaction_id: transactionId }),
        });
        alert("Book returned successfully.");
        await loadHistory();
        await loadBooks();
    } catch (error) {
        alert(error.message);
    }
}

async function loadHistory() {
    try {
        const history = await request("/borrow/history", { headers: authHeaders() });
        const container = document.getElementById("history");
        container.innerHTML = "";

        if (!history.length) {
            container.innerHTML = '<p class="empty">No borrowing history yet.</p>';
            return;
        }

        history.forEach((item) => {
            const div = document.createElement("div");
            div.className = "history-item";
            div.innerHTML = `
                <p><b>Transaction:</b> ${item.transaction_id}</p>
                <p><b>ISBN:</b> ${item.isbn}</p>
                <p><b>Status:</b> ${item.status}</p>
                <p><b>Due:</b> ${new Date(item.due_date).toLocaleDateString()}</p>
                ${item.status === "borrowed" ? `<button onclick="returnBook(${item.transaction_id})">Return</button>` : ""}
            `;
            container.appendChild(div);
        });
    } catch (error) {
        document.getElementById("history").textContent = error.message;
    }
}

async function loadReports() {
    try {
        const reports = await request("/reports", { headers: authHeaders() });
        document.getElementById("reports").textContent = JSON.stringify(reports, null, 2);
    } catch (error) {
        document.getElementById("reports").textContent = error.message;
    }
}

async function initialisePage() {
    if (!token) {
        showAuth();
        return;
    }

    try {
        showApp();
        await loadCurrentUser();
        await loadBooks();
    } catch (error) {
        logout();
        setMessage("loginMessage", "Session expired. Please login again.", "error");
    }
}

initialisePage();
