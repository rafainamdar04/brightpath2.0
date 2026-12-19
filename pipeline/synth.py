"""Writes a small fake survey file with the real 2024 column names, for tests and local runs.
It is NOT real data: role patterns are invented so the code paths can be exercised."""
import csv, random, sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from roles import ROLES

OPTIONS = {
 "LanguageHaveWorkedWith": "JavaScript;SQL;HTML/CSS;Python;TypeScript;Bash/Shell (all shells);Java;C#;C++;PHP;C;Go;PowerShell;Rust;Kotlin;Dart;Ruby;Swift;R;MATLAB;Scala;Solidity;Assembly;Lua",
 "DatabaseHaveWorkedWith": "PostgreSQL;MySQL;SQLite;Microsoft SQL Server;MongoDB;Redis;Elasticsearch;Oracle;BigQuery;Snowflake;Databricks SQL;Cassandra",
 "PlatformHaveWorkedWith": "Amazon Web Services (AWS);Microsoft Azure;Google Cloud;Cloudflare;Firebase;Vercel;Heroku;Databricks",
 "WebframeHaveWorkedWith": "React;Node.js;jQuery;Angular;ASP.NET CORE;Next.js;Express;Vue.js;Spring Boot;Flask;Django;FastAPI;Laravel",
 "EmbeddedHaveWorkedWith": "Raspberry Pi;CMake;Arduino;GNU GCC;PlatformIO",
 "MiscTechHaveWorkedWith": ".NET (5+) ;Pandas;NumPy;Apache Kafka;Flutter;Torch/PyTorch;React Native;Scikit-Learn;TensorFlow;Opencv;Qt;CUDA;Apache Spark;SwiftUI;Hugging Face Transformers;Keras;Hadoop;mlflow",
 "ToolsTechHaveWorkedWith": "Docker;npm;Pip;Kubernetes;Yarn;Webpack;Vite;Make;Maven (build tool);Gradle;Terraform;Ansible;Unity 3D;Unreal Engine;Godot",
 "NEWCollabToolsHaveWorkedWith": "Visual Studio Code;Vim;Jupyter Notebook/JupyterLab;Android Studio;Xcode;RStudio;DataGrip",
 "OfficeStackAsyncHaveWorkedWith": "Jira;Confluence;Notion;Miro;Trello",
}
SIG = {
 "fullstack": "JavaScript TypeScript React Node.js HTML/CSS PostgreSQL Docker npm",
 "backend": "Java Python SQL PostgreSQL Docker Spring Boot Redis Kubernetes",
 "frontend": "JavaScript TypeScript React HTML/CSS npm Vite Angular",
 "desktop-enterprise": "C# .NET (5+)  SQL Microsoft SQL Server",
 "mobile": "Kotlin Swift Dart Flutter Android Studio Xcode Firebase React Native",
 "embedded": "C C++ Assembly Arduino CMake GNU GCC Raspberry Pi",
 "game": "C# C++ Unity 3D Unreal Engine Godot Lua",
 "qa": "Python Java JavaScript Jira SQL",
 "ai-developer": "Python Torch/PyTorch Hugging Face Transformers Pandas NumPy Docker",
 "data-scientist": "Python SQL Pandas NumPy Scikit-Learn Jupyter Notebook/JupyterLab R Torch/PyTorch",
 "data-engineer": "Python SQL Apache Spark Snowflake Databricks Apache Kafka Docker Amazon Web Services (AWS)",
 "data-analyst": "SQL Python R Jupyter Notebook/JupyterLab Pandas BigQuery",
 "devops": "Bash/Shell (all shells) Docker Kubernetes Terraform Ansible Amazon Web Services (AWS) Python Go",
 "cloud": "Amazon Web Services (AWS) Microsoft Azure Terraform Kubernetes Docker",
 "sre": "Go Python Kubernetes Docker Terraform Bash/Shell (all shells)",
 "sysadmin": "PowerShell Bash/Shell (all shells) Microsoft Azure Ansible",
 "dba": "SQL Microsoft SQL Server Oracle PostgreSQL MySQL",
 "security": "Python Bash/Shell (all shells) C Assembly",
 "blockchain": "Solidity TypeScript Rust Node.js",
 "hardware": "C C++ MATLAB Python Arduino",
 "product-manager": "SQL Jira Confluence Python Miro",
 "designer": "HTML/CSS JavaScript Miro Notion",
}

def main(out, n=12000, seed=7):
    rnd = random.Random(seed)
    cols = ["ResponseId", "MainBranch", "DevType", "YearsCodePro", "Country"] + list(OPTIONS)
    allopts = {q: v.split(";") for q, v in OPTIONS.items()}
    weights = [30, 20, 10, 6, 6, 4, 3, 3, 3, 4, 4, 3, 4, 3, 2, 2, 1, 2, 1, 1, 2, 2]
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols)
        for i in range(n):
            r = rnd.choices(ROLES, weights)[0] if rnd.random() > 0.08 else ("Student", "s", "s", "s")
            sig = set(SIG.get(r[1], "").split(" "))
            row = [i + 1, "I am a developer by profession" if rnd.random() > 0.1 else "I code primarily as a hobby", r[0],
                   rnd.choice(["Less than 1 year", "1", "2", "3", "5", "8", "12", "20"]), rnd.choice(["India", "Germany", "United States of America"])]
            for q, opts in allopts.items():
                pick = [o for o in opts if (rnd.random() < (0.7 if any(o.startswith(s) or s.startswith(o) for s in sig if s) else 0.08))]
                row.append(";".join(pick) if pick else "NA")
            w.writerow(row)

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12000)
