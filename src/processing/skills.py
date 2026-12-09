
import re

SKILLS = {
    "Python": ("Ngôn ngữ", r"\bpython\b"),
    "Java": ("Ngôn ngữ", r"\bjava\b(?!\s*script)"),
    "JavaScript": ("Ngôn ngữ", r"javascript|(?<![\.\w])js\b"),
    "TypeScript": ("Ngôn ngữ", r"typescript"),
    "C#": ("Ngôn ngữ", r"c#|c sharp"),
    "C++": ("Ngôn ngữ", r"c\+\+"),
    "PHP": ("Ngôn ngữ", r"\bphp\b"),
    "Go": ("Ngôn ngữ", r"\bgolang\b|\bgo (?:lang|developer|engineer)\b|[/,(&]\s?go\b|\bgo\s?[/,)&]"),
    "Kotlin": ("Ngôn ngữ", r"\bkotlin\b"),
    "Swift": ("Ngôn ngữ", r"\bswift\b"),
    "Dart": ("Ngôn ngữ", r"\bdart\b"),
    "Ruby": ("Ngôn ngữ", r"\bruby\b"),
    "Rust": ("Ngôn ngữ", r"\brust\b"),
    "Scala": ("Ngôn ngữ", r"\bscala\b"),
    "SQL": ("Ngôn ngữ", r"\bsql\b"),
    "HTML/CSS": ("Ngôn ngữ", r"\bhtml5?\b|\bcss3?\b"),
    
    "React": ("Framework", r"\breact(?:\.?js)?\b(?![ -]?native)"),
    "React Native": ("Framework", r"react[ -]?native"),
    "Vue.js": ("Framework", r"\bvue(?:\.?js)?\b"),
    "Angular": ("Framework", r"\bangular"),
    "Next.js": ("Framework", r"\bnext\.?js\b"),
    "Node.js": ("Framework", r"\bnode\.?js\b|\bnodejs\b"),
    "Spring": ("Framework", r"\bspring(?:[ -]?boot)?\b"),
    ".NET": ("Framework", r"\.net\b|dotnet|asp\.net"),
    "Django": ("Framework", r"\bdjango\b"),
    "Flask": ("Framework", r"\bflask\b"),
    "FastAPI": ("Framework", r"\bfastapi\b"),
    "Laravel": ("Framework", r"\blaravel\b"),
    "Flutter": ("Framework", r"\bflutter\b"),
    "Tailwind CSS": ("Framework", r"\btailwind"),
    
    "MySQL": ("CSDL", r"\bmysql\b"),
    "PostgreSQL": ("CSDL", r"\bpostgres(?:ql)?\b"),
    "SQL Server": ("CSDL", r"sql server|\bmssql\b"),
    "Oracle": ("CSDL", r"\boracle\b"),
    "MongoDB": ("CSDL", r"\bmongo(?:db)?\b"),
    "Redis": ("CSDL", r"\bredis\b"),
    "Elasticsearch": ("CSDL", r"elastic ?search"),
    
    "AWS": ("Cloud/DevOps", r"\baws\b|amazon web services"),
    "Azure": ("Cloud/DevOps", r"\bazure\b"),
    "GCP": ("Cloud/DevOps", r"\bgcp\b|google cloud"),
    "Docker": ("Cloud/DevOps", r"\bdocker\b"),
    "Kubernetes": ("Cloud/DevOps", r"kubernetes|\bk8s\b"),
    "Linux": ("Cloud/DevOps", r"\blinux\b"),
    "CI/CD": ("Cloud/DevOps", r"ci ?/ ?cd|\bcicd\b|jenkins|github actions|gitlab ci"),
    "Terraform": ("Cloud/DevOps", r"\bterraform\b"),
    "Kafka": ("Cloud/DevOps", r"\bkafka\b"),
    "RabbitMQ": ("Cloud/DevOps", r"rabbitmq"),
    "Microservices": ("Cloud/DevOps", r"micro-?services?"),
    "REST API": ("Cloud/DevOps", r"\brest(?:ful)?[ -]?apis?\b|\brestful\b"),
    "GraphQL": ("Cloud/DevOps", r"graphql"),
    
    "Machine Learning": ("Dữ liệu/AI", r"machine learning|học máy|\bml\b"),
    "Deep Learning": ("Dữ liệu/AI", r"deep learning|học sâu"),
    "LLM / GenAI": ("Dữ liệu/AI", r"\bllms?\b|generative ai|\bgen ?ai\b|large language model"),
    "NLP": ("Dữ liệu/AI", r"\bnlp\b|natural language processing"),
    "Computer Vision": ("Dữ liệu/AI", r"computer vision|thị giác máy tính"),
    "TensorFlow": ("Dữ liệu/AI", r"tensorflow"),
    "PyTorch": ("Dữ liệu/AI", r"pytorch"),
    "Pandas": ("Dữ liệu/AI", r"\bpandas\b"),
    "Spark": ("Dữ liệu/AI", r"\bspark\b"),
    "Airflow": ("Dữ liệu/AI", r"\bairflow\b"),
    "Power BI": ("Dữ liệu/AI", r"power ?bi"),
    "Tableau": ("Dữ liệu/AI", r"\btableau\b"),
    
    "Selenium": ("Kiểm thử", r"selenium"),
    "Automation Test": ("Kiểm thử", r"automation test|test automation|kiểm thử tự động|automated test"),
    "Manual Test": ("Kiểm thử", r"manual test|kiểm thử thủ công"),
    "JMeter": ("Kiểm thử", r"jmeter"),
    "Postman": ("Kiểm thử", r"postman"),
    "Appium": ("Kiểm thử", r"appium"),
    
    "Git": ("Công cụ", r"\bgit\b|github|gitlab|bitbucket"),
    "Agile/Scrum": ("Công cụ", r"\bagile\b|\bscrum\b|\bkanban\b"),
    "Jira": ("Công cụ", r"\bjira\b"),
    "Figma": ("Công cụ", r"\bfigma\b"),
    "Unity": ("Công cụ", r"\bunity(?:3d)?\b"),
    "Blockchain": ("Công cụ", r"blockchain|solidity|\bweb3\b"),
    
    "Tiếng Anh": ("Ngoại ngữ", r"english|tiếng anh|\bielts\b|\btoeic\b"),
    "Tiếng Nhật": ("Ngoại ngữ", r"japanese|tiếng nhật|\bjlpt\b"),
}



def skill_category(name):
    if name in SKILLS:
        category, pattern = SKILLS[name]
        return category
    return None


def extract_skills(text):
    if text is None:
        return []
    text = text.lower()
    found = []
    for name in SKILLS:
        category, pattern = SKILLS[name]
        if re.search(pattern, text):
            found.append(name)
    return found
