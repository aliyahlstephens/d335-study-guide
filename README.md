# 🐍 WGU D335 Interactive Python Sandbox & Practice Exam Simulator

[Launch Live Study App →](https://aliyahlstephens.github.io/d335-study-guide)

An interactive, browser-based Python 3 IDE and practice exam simulator built specifically for WGU D335: Introduction to Programming in Python. Designed to mirror the exact hands-on coding style, whitespace strictness, and problem patterns tested on the D335 Objective Assessment (OA).

## ✨ Features

- **150 Randomized Practice Questions:** Covers all 15 core problem archetypes with 10 unique variations per archetype—giving you fresh variables, scenarios, and edge cases every time you practice.
- **Realistic 15-Question OA Simulator:** Dynamically builds a 15-question practice exam (1 random variation from each of the 15 categories) with an optional 120-minute WGU OA countdown timer and end-of-test score breakdown.
- **In-Browser Python 3 Runtime (Pyodide):** Run real Python code—including `input()`, `math`, `csv`, and `.txt`/`.csv` file I/O—directly in your browser with zero setup or installs.
- **zyBooks-Style Output Diff Checker:** Compares your output against expected test cases character-by-character, highlighting whitespace, capitalization, and newline mismatches.
- **Line-by-Line Progressive Hints:** Reveal one commented line of the solution at a time when you get stuck instead of spoiling the whole answer.
- **Collapsible Teach Mode:** Side-panel lesson breakdowns covering key Python syntax, step-by-step logic blueprints, and common D335 formatting traps.
- **Local Progress & Mastery Tracking:** Automatically saves your solved and hint-free "Mastered" questions in your browser (localStorage).

## 🚀 How to Use

1. Open [aliyahlstephens.github.io/d335-study-guide](https://aliyahlstephens.github.io/d335-study-guide).
2. Choose **Take Practice Test** for a randomized 15-question mock OA, or **Practice by Topic** to drill specific concepts (like dictionaries, try/except, or CSV parsing).
3. Write your solution in the editor, enter test inputs in the stdin console if needed, and click **Run code** to check your output against the test suite.

## Local development

Python runs in the browser with Pyodide. There is no application server.

```bash
npm install
npm run dev
```

Open the URL Vite prints (http://127.0.0.1:5173). The first **Run code** downloads the Python runtime into the page.

`npm run generate` rebuilds `src/data/questions.json` (15 patterns × 10 variations).
