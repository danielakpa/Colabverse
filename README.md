# ColabVerse 🚀

**Connect. Learn. Collaborate.**

ColabVerse is a developer collaboration platform built to help programmers connect, share knowledge, form development teams, and work together on software projects.

🌐 **Live Website:** https://colabverse.name.ng

## ✨ Features

- **Private Development Groups** — Create private groups, invite developers, and collaborate with accepted members.
- **GitHub Integration** — Connect GitHub repositories to development groups and work with repository resources.
- **Live Meetings** — Communicate with group members through real-time voice and video meetings powered by LiveKit.
- **Developer Q&A** — Ask programming questions, share solutions, and learn from other developers.
- **Developer Profiles** — Create profiles to present your information and connect with other programmers.
- **Google Authentication** — Sign in and register using Google.
- **Group Communication** — Stay connected with group members through real-time notifications and updates.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web application framework |
| PostgreSQL | Relational database |
| Django Channels | Real-time communication |
| Redis | Real-time messaging support |
| LiveKit | Voice and video meetings |
| GitHub API | GitHub repository integration |
| HTML, CSS & JavaScript | Frontend development |

## ⚙️ Local Setup

### Prerequisites

Make sure you have the following installed:

- Python 3
- PostgreSQL
- Redis (for real-time features)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/danielakpa/Colabverse.git
cd Colabverse
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and configure the environment variables required by the application.

These include the appropriate database, Django, Google OAuth, GitHub, LiveKit, and Redis settings.

Keep your credentials and secret keys private. Do not commit your `.env` file to GitHub.

### 5. Run database migrations

```bash
python3 manage.py migrate
```

### 6. Start the development server

```bash
python3 manage.py runserver
```

Open the local development address displayed in your terminal.

## 🚀 Future Plans

ColabVerse is being developed with plans to introduce more AI-powered development tools, including:

- Shared AI assistant for development groups.
- AI-powered GitHub repository analysis.
- Deep Research for development teams.
- AI project planning and discussion summaries.

## 📌 Project Status

ColabVerse is under active development. New features, improvements, and collaboration tools are being introduced as development continues.

## 📄 License

License information will be added when a license is selected.

## 👨‍💻 Author

**Daniel Akpa**

- GitHub: https://github.com/danielakpa
- LinkedIn: https://www.linkedin.com/in/daniel-akpa-b216bb419
