"""Crosswalk from Stack Overflow Developer Survey 2024 answer labels to BrightPath skill ids.

The survey decides WHICH skills exist and how roles use them. This file only says how a
survey label is spelled in a resume (aliases), so that the extractor can find it.
Flags:  cs = match case-sensitively on the exact token (e.g. "R", "C", "Go")
        skip = never extract from text (too ambiguous, e.g. "Make"), still usable via the skill picker
"""
import re

# question column -> category shown in the UI (2024 and 2026 columns; a year uses the ones it has)
QUESTIONS = {
    # 2026 columns
    "LanguagesHaveWorkedWith": "Languages",
    "DatabasesHaveWorkedWith": "Databases",
    "CloudPlatHaveWorkedWith": "Cloud and DevOps",
    "WebFrameworkHaveWorkedWith": "Web frameworks",
    "CodeTestHaveWorkedWith": "Testing and quality",
    "DevIDEHaveWorkedWith": "Developer tools",
    "SecOpsHaveWorkedWith": "Security",
    "AIOrchHaveWorkedWith": "AI frameworks",
    "AIObsHaveWorkedWith": "AI and ML ops",
    # 2024 columns
    "LanguageHaveWorkedWith": "Languages",
    "DatabaseHaveWorkedWith": "Databases",
    "PlatformHaveWorkedWith": "Cloud and platforms",
    "WebframeHaveWorkedWith": "Web frameworks",
    "MiscTechHaveWorkedWith": "Libraries and frameworks",
    "ToolsTechHaveWorkedWith": "Tools and DevOps",
    "EmbeddedHaveWorkedWith": "Embedded",
    "NEWCollabToolsHaveWorkedWith": "Developer tools",
    "OfficeStackAsyncHaveWorkedWith": "Workflow",
}

# Only these answers are kept from the editor/workflow questions (the rest, like Vim or Slack, say little about a role).
KEEP_ONLY = {
    "NEWCollabToolsHaveWorkedWith": {"Jupyter Notebook/JupyterLab", "RStudio", "Android Studio", "Xcode", "DataGrip", "Spyder", "IPython"},
    "DevIDEHaveWorkedWith": {"Jupyter Notebook/JupyterLab", "RStudio", "R Studio", "Android Studio", "Xcode", "DataGrip", "Spyder", "IPython"},
    "OfficeStackAsyncHaveWorkedWith": {"Jira", "Confluence", "Azure Devops", "Miro", "Notion"},
}

# label -> (display name, extra aliases, flags). Labels not listed use their own text.
OVERRIDES = {
    "HTML/CSS": ("HTML/CSS", ["html", "css", "html5", "css3", "scss", "sass"], ""),
    "Bash/Shell (all shells)": ("Bash/Shell", ["bash", "shell scripting", "shell script", "zsh", "unix shell"], ""),
    "C#": ("C#", ["c#", "csharp", "c sharp"], ""),
    "C++": ("C++", ["c++", "cpp"], ""),
    "C": ("C", ["C"], "cs"),
    "R": ("R", ["R", "r programming", "rlang"], "cs"),
    "Go": ("Go", ["golang", "Go", "go lang"], "cs"),
    "Visual Basic (.Net)": ("Visual Basic .NET", ["vb.net", "visual basic"], ""),
    "Assembly": ("Assembly", ["assembly language", "x86 assembly", "arm assembly"], ""),
    "Lisp": ("Lisp", ["common lisp"], ""),
    "Julia": ("Julia", ["julia language", "julialang"], ""),
    "Ada": ("Ada", ["ada language"], ""),
    "Crystal": ("Crystal", ["crystal language"], "skip"),
    "Zephyr": ("Zephyr", ["zephyr rtos"], ""),
    "Nim": ("Nim", ["nim language"], "skip"),
    "Apex": ("Apex", ["salesforce apex"], ""),
    "Cobol": ("COBOL", ["cobol"], ""),
    "MATLAB": ("MATLAB", ["matlab", "simulink"], ""),
    "Delphi": ("Delphi", ["delphi"], ""),
    "Microsoft SQL Server": ("SQL Server", ["sql server", "mssql", "ms sql", "t-sql", "tsql"], ""),
    "PostgreSQL": ("PostgreSQL", ["postgresql", "postgres", "psql"], ""),
    "MongoDB": ("MongoDB", ["mongodb", "mongo db", "mongoose"], ""),
    "Oracle": ("Oracle DB", ["oracle database", "oracle db", "pl/sql", "plsql", "oracle sql"], ""),
    "Dynamodb": ("DynamoDB", ["dynamodb"], ""),
    "Firebase Realtime Database": ("Firebase Realtime DB", ["firebase realtime database"], ""),
    "Cloud Firestore": ("Firestore", ["firestore", "cloud firestore"], ""),
    "Cosmos DB": ("Cosmos DB", ["cosmos db", "cosmosdb"], ""),
    "Neo4J": ("Neo4j", ["neo4j", "cypher query"], ""),
    "Databricks SQL": ("Databricks SQL", ["databricks sql"], ""),
    "Elasticsearch": ("Elasticsearch", ["elasticsearch", "elastic search", "elk stack", "opensearch"], ""),
    "H2": ("H2", ["h2 database"], ""),
    "Amazon Web Services (AWS)": ("AWS", ["aws", "amazon web services", "ec2", "s3", "aws lambda", "sagemaker"], ""),
    "Microsoft Azure": ("Azure", ["azure", "microsoft azure"], ""),
    "Google Cloud": ("Google Cloud", ["gcp", "google cloud", "google cloud platform"], ""),
    "Digital Ocean": ("DigitalOcean", ["digitalocean", "digital ocean"], ""),
    "Linode, now Akamai": ("Linode", ["linode"], ""),
    "Oracle Cloud Infrastructure (OCI)": ("Oracle Cloud", ["oracle cloud", "oci"], ""),
    "IBM Cloud Or Watson": ("IBM Cloud", ["ibm cloud", "watson"], ""),
    "Managed Hosting": ("Managed hosting", [], "skip"),
    "Colocation": ("Colocation", [], "skip"),
    "Render": ("Render", ["render.com"], ""),
    "Fly.io": ("Fly.io", ["fly.io"], ""),
    "ASP.NET CORE": ("ASP.NET Core", ["asp.net core", ".net core", "aspnet core"], ""),
    "ASP.NET": ("ASP.NET", ["asp.net", "asp.net mvc"], ""),
    "Node.js": ("Node.js", ["node.js", "nodejs", "node js"], ""),
    "Express": ("Express", ["express.js", "expressjs", "express js"], ""),
    "Vue.js": ("Vue.js", ["vue", "vue.js", "vuejs"], ""),
    "Next.js": ("Next.js", ["next.js", "nextjs"], ""),
    "Nuxt.js": ("Nuxt", ["nuxt", "nuxt.js"], ""),
    "Spring Boot": ("Spring Boot", ["spring boot", "springboot"], ""),
    "Ruby on Rails": ("Ruby on Rails", ["rails", "ruby on rails", "ror"], ""),
    "Svelte": ("Svelte", ["svelte", "sveltekit"], ""),
    "Htmx": ("htmx", ["htmx"], ""),
    "Astro": ("Astro", ["astro.build", "astro framework"], ""),
    "Solid.js": ("SolidJS", ["solidjs", "solid.js"], ""),
    "Remix": ("Remix", ["remix.run", "remix framework"], ""),
    "Phoenix": ("Phoenix", ["phoenix framework", "elixir phoenix"], ""),
    "Play Framework": ("Play Framework", ["play framework"], ""),
    "Elm": ("Elm", ["elm language", "elm-lang"], ""),
    "Deno": ("Deno", ["deno"], ""),
    "Yii 2": ("Yii", ["yii", "yii2"], ""),
    "AngularJS": ("AngularJS", ["angularjs", "angular.js"], ""),
    ".NET (5+) ": (".NET", [".net", "dotnet", ".net 6", ".net 8"], ""),
    ".NET Framework (1.0 - 4.8)": (".NET Framework", [".net framework"], ""),
    ".NET MAUI": (".NET MAUI", [".net maui", "maui"], ""),
    "Torch/PyTorch": ("PyTorch", ["pytorch", "torch"], ""),
    "Scikit-Learn": ("scikit-learn", ["scikit-learn", "sklearn", "scikit learn"], ""),
    "Opencv": ("OpenCV", ["opencv", "cv2"], ""),
    "Hugging Face Transformers": ("Hugging Face", ["hugging face", "huggingface", "transformers library"], ""),
    "Apache Spark": ("Apache Spark", ["spark", "pyspark", "apache spark"], ""),
    "Apache Kafka": ("Apache Kafka", ["kafka", "apache kafka"], ""),
    "Spring Framework": ("Spring", ["spring framework", "spring mvc"], ""),
    "Qt": ("Qt", ["qt framework", "pyqt", "qt5", "qt6"], ""),
    "GTK": ("GTK", ["gtk"], ""),
    "mlflow": ("MLflow", ["mlflow"], ""),
    "Tidyverse": ("tidyverse", ["tidyverse", "dplyr", "ggplot2"], ""),
    "JAX": ("JAX", ["jax"], ""),
    "Ruff": ("Ruff", ["ruff"], ""),
    "Roslyn": ("Roslyn", ["roslyn"], ""),
    "MFC": ("MFC", ["mfc"], ""),
    "Ktor": ("Ktor", ["ktor"], ""),
    "Pip": ("pip", ["pip"], "skip"),
    "npm": ("npm", ["npm"], ""),
    "Make": ("Make", ["makefile", "gnu make"], ""),
    "Maven (build tool)": ("Maven", ["maven"], ""),
    "Visual Studio Solution": ("Visual Studio solutions", [], "skip"),
    "MSBuild": ("MSBuild", ["msbuild"], ""),
    "APT": ("APT", [], "skip"),
    "Pacman": ("Pacman", [], "skip"),
    "Homebrew": ("Homebrew", ["homebrew"], ""),
    "Chocolatey": ("Chocolatey", ["chocolatey"], ""),
    "Unity 3D": ("Unity", ["unity", "unity3d", "unity 3d"], ""),
    "Unreal Engine": ("Unreal Engine", ["unreal engine", "ue4", "ue5", "unreal"], ""),
    "Godot": ("Godot", ["godot"], ""),
    "Google Test": ("GoogleTest", ["google test", "googletest", "gtest"], ""),
    "Ant": ("Apache Ant", ["apache ant"], ""),
    "Nix": ("Nix", ["nixos", "nix flakes"], ""),
    "Bun": ("Bun", ["bun.js", "bun runtime"], ""),
    "Chef": ("Chef", ["chef infra", "opscode chef"], ""),
    "Puppet": ("Puppet", ["puppet"], ""),
    "Dagger": ("Dagger", ["dagger.io"], ""),
    "Ninja": ("Ninja", ["ninja build"], ""),
    "LLVM's Clang": ("Clang/LLVM", ["clang", "llvm"], ""),
    "GNU GCC": ("GCC", ["gcc"], ""),
    "MSVC": ("MSVC", ["msvc"], ""),
    "Cargo": ("Cargo", ["cargo"], "skip"),
    "Raspberry Pi": ("Raspberry Pi", ["raspberry pi", "raspberrypi"], ""),
    "Rasberry Pi": ("Raspberry Pi", ["raspberry pi", "raspberrypi"], ""),  # the 2024 survey spells it this way
    "PlatformIO": ("PlatformIO", ["platformio"], ""),
    "Catch2": ("Catch2", ["catch2"], ""),
    "Micronaut": ("Micronaut", ["micronaut"], ""),
    "ZMK": ("ZMK", [], "skip"), "CUTE": ("CUTE", [], "skip"), "build2": ("build2", [], "skip"),
    "Jupyter Notebook/JupyterLab": ("Jupyter", ["jupyter", "jupyter notebook", "jupyterlab", "google colab", "colab"], ""),
    "Azure Devops": ("Azure DevOps", ["azure devops", "azure pipelines"], ""),
    "Miro": ("Miro", ["miro"], ""),
    "Notion": ("Notion", ["notion"], ""),
}

# 2026 spellings of answers that 2024 also had, so both years land on one skill
LABEL_ALIAS = {"Docker / Docker Compose": "Docker", "R Studio": "RStudio", "Hetzner Cloud": "Hetzner", "OVHcloud": "OVH",
               "Weights &amp; Biases": "Weights & Biases"}
DROP = {"Other", "Other, please specify", "NA", ""}
SKIP_EXTRACT = {"uv", "Poetry", "Hono", "Lit", "Lustre", "Leptos", "Odin", "Gleam", "Mojo", "Canary", "Graphite", "Bruno", "Respan",
                "Moda", "Ashr", "Chamber", "Instructor", "Strands", "Teleport", "Wiz", "Sonar", "Railway", "Kiro", "Trae", "Antigravity",
                "Terminal Use", "Hermes Agent", "Create", "Glue", "Pi", "Delinea", "Ellipsis", "Qodo", "Sourcery", "Greptile", "Atomic Agents",
                "Future AGI", "Sentrial", "Galileo AI", "Opik", "Agno", "21st.dev", "GripTape", "Helix", "Kate", "Nano"}

def slug(label: str) -> str:
    s = label.strip().lower().replace("c++", "cpp").replace("c#", "csharp").replace("f#", "fsharp").replace(".net", "dotnet")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "x"

def skill_for(question: str, label: str):
    """Return the skill record for a survey answer, or None if the answer is dropped."""
    keep = KEEP_ONLY.get(question)
    if keep is not None and label not in keep:
        return None
    label = LABEL_ALIAS.get(label, label)
    if label.strip() in DROP:
        return None
    name, aliases, flags = OVERRIDES.get(label, (label.strip(), [], "skip" if label in SKIP_EXTRACT else ""))
    cs = "cs" in flags
    exact = [name] if cs else []
    al = []
    for a in ([] if cs else [name.lower()]) + aliases:
        a2 = a if a in exact else a.lower()
        if a2 and a2 not in al and a2 not in exact:
            al.append(a2)
    return {
        "id": slug(label if label not in ("C", "R", "Go") else {"C": "c-lang", "R": "r-lang", "Go": "go-lang"}[label]),
        "label": label,
        "name": name,
        "cat": QUESTIONS[question],
        "aliases": [] if "skip" in flags else al,
        "exact": [] if "skip" in flags else exact,
    }

# Tools people pick up along the way (package managers, trackers, IDE solution files). They stay in the
# model as signals, but the app does not list them as learning goals.
NOT_A_GOAL = {"pip", "npm", "yarn", "pnpm", "nuget", "homebrew", "chocolatey", "composer", "apt", "pacman",
              "visual-studio-solution", "msbuild", "jira", "confluence", "notion", "miro", "azure-devops", "ipython",
              "uv", "poetry", "conda", "rubygems-bundler", "winget"}
