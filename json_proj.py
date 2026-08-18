import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel


load_dotenv()

my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("GROQ_API_KEY environment variable is not set.")


client = Groq(api_key=my_api_key)

model = "openai/gpt-oss-120b"


job_description = """
Description:
Do you want to solve real customer problems through innovative technology?
Do you enjoy working on scalable services in a collaborative team environment?
Do you want to see your code directly impact millions of customers worldwide?

At Amazon, we hire the best minds in technology to innovate and build on behalf
of our customers.

Our Software Development Engineers (SDEs) use modern technology to solve
complex problems.

Key job responsibilities:

- Collaborate and communicate effectively with experienced cross-disciplinary
  Amazonians to design, build, and operate innovative products and services.
- Design and develop scalable solutions using cloud-native architectures and
  microservices in a large distributed computing environment.
- Participate in code reviews and contribute to technical documentation.
- Build and maintain resilient distributed systems that are scalable,
  fault-tolerant, and cost-effective.
- Leverage and contribute to the development of GenAI and AI-powered tools.
- Write clean, maintainable code following best practices and design patterns.
- Work in an agile environment practicing CI/CD principles.
- Demonstrate operational excellence through monitoring, troubleshooting,
  and resolving production issues.

Basic Qualifications:

- Experience with at least one general-purpose programming language such as
  Java, Python, C++, C#, Go, Rust, or TypeScript.
- Experience with data structure implementation, basic algorithm development,
  and/or object-oriented design principles.
- Currently has, or is in the process of obtaining a bachelor's degree in
  Computer Science, Computer Engineering, Data Science, Information Systems,
  or related STEM fields.
- Must be 18 years of age or older.

Preferred Qualifications:

- Experience from previous technical internship(s) or demonstrated project
  experience.
- Experience with AI tools for development productivity.
- Cloud platforms, preferably AWS.
- Database systems (SQL and NoSQL).
- Contributing to open-source projects.
- Version control systems.
- Debugging and troubleshooting complex systems.
- Demonstrated ability to learn and adapt to new technologies quickly.
- Basic understanding of software development lifecycle (SDLC).
- Strong problem-solving and analytical skills.
- Excellent written and verbal communication skills.
"""


class JobD(BaseModel):
    required_skills: list[str]
    preffered_skills: list[str]
    minimum_experience: float | None
    education_requirements: list[str]
    responsibilities: list[str]


jobd_schema = JobD.model_json_schema()


system_prompt = f"""
You are an expert HR assistant.

Your job is to analyze job descriptions and extract
structured information from them.

Return ONLY valid JSON matching this Schema:

{jobd_schema}

IMPORTANT:

Do not return the schema itself.

Do not return fields like "properties", "title" or "type".

Fill the schema with actual information extracted
from the job description.

If minimum experience is not mentioned in the job description,
return null for that field.

If information for a list is missing,
return an empty list.

Do not invent information.
"""


user_prompt = f"""
Analyze the following job description:

{job_description}
"""


message_system = {
    "role": "system",
    "content": system_prompt
}


message_user = {
    "role": "user",
    "content": user_prompt
}


response_format = {
    "type": "json_object"
}


messages = [message_system, message_user]


response = client.chat.completions.create(
    model=model,
    messages=messages,
    response_format=response_format
)


answer = response.choices[0].message.content

raw_json = answer

job_data = json.loads(raw_json)

job = JobD(**job_data)

print(job.minimum_experience)
print(job.education_requirements)


class MatchResult(BaseModel):
    details: dict
    score: float


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = []


class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_years: float | None = None
    education: list[str] = []
    experiences: list[Experience] = []
    skills: list[str] = []
    projects: list[str] = []
    certifications: list[str] = []


resume_schema = Resume.model_json_schema()


def final_score(job_resume):

    match_schema = MatchResult.model_json_schema()

    prompt = f"""
You are an HR recruiter and compare the candidate's resume
with the job description.

JOB DESCRIPTION:

{job.model_dump_json(indent=2)}


CANDIDATE RESUME:

{job_resume.model_dump_json(indent=2)}


Return a JSON object matching this schema:

{match_schema}


Give me:

1. candidate name
2. matching skills
3. missing important skills
4. whether experience requirement is met
5. overall match percentage from 0 to 100
6. a short final verdict

Keep the response concise and to the point.
"""


    message = {
        "role": "user",
        "content": prompt
    }


    messages = [message]


    response_format = {
        "type": "json_object"
    }


    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=response_format
    )


    # JSON string ko dictionary mein convert karna
    data = json.loads(response.choices[0].message.content)

    return MatchResult(**data)


def parse_resume(resume_text):

    prompt = f"""
You are an expert resume parser.

Extract information from the resume based on its meaning,
not only based on section headings.

Different resumes may use different headings.

For example:

- Experience
- Professional
- Work History
- Employment
- Internships

These may all contain relevant experiences.

Skills may also appear in the skills, work experience,
internship or projects.

Return ONLY valid JSON matching this schema:

{resume_schema}

IMPORTANT:

If a value is not available return null.

Include internships inside experiences.

Extract skills mentioned across the entire resume.

Fill the schema with actual information extracted
from the resume.

If information for a list is missing,
return an empty list.

Do not invent information.
"""


    user_prompt = f"""
Parse the following resume:

{resume_text}
"""


    message_user = {
        "role": "user",
        "content": user_prompt
    }


    message_system = {
        "role": "system",
        "content": prompt
    }


    messages = [message_system, message_user]


    response_format = {
        "type": "json_object"
    }


    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=response_format
    )


    # IMPORTANT:
    # response content JSON string hai
    # isliye json.loads() sirf EK BAAR

    raw_output = response.choices[0].message.content

    data = json.loads(raw_output)

    resume = Resume(**data)

    return resume


from pypdf import PdfReader
from docx import Document


def read_pdf(file_path):

    reader = PdfReader(file_path)

    text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    return text


def read_docx(file_path):

    document = Document(file_path)

    text = ""

    for paragraph in document.paragraphs:

        if paragraph.text.strip():
            text += paragraph.text + "\n"


    for table in document.tables:

        for row in table.rows:

            for cell in row.cells:

                if cell.text.strip():
                    text += cell.text + "\n"


    return text


def read_resume(file_path):

    if file_path.suffix.lower() == ".pdf":

        return read_pdf(file_path)

    elif file_path.suffix.lower() == ".docx":

        return read_docx(file_path)

    else:

        return None


resume_folder = Path("resumes")

all_results = []


for file_path in resume_folder.iterdir():

    if file_path.suffix.lower() not in [".pdf", ".docx"]:
        continue


    print("\nProcessing:", file_path.name)


    resume_text = read_resume(file_path)


    parsed_resume = parse_resume(resume_text)


    print("Candidate:", parsed_resume.name)


    time.sleep(5)


    result = final_score(parsed_resume)


    time.sleep(5)


    print("Score:", result.score)


    all_results.append({
        "name": parsed_resume.name,
        "score": result.score,
        "details": result.details
    })


all_results.sort(
    key=lambda candidate: candidate["score"],
    reverse=True
)


top_2 = all_results[:2]

worst_2 = all_results[-2:]


print("\nTOP 2 CANDIDATES")


for candidate in top_2:

    print(
        candidate["name"],
        "-",
        candidate["score"],
        "%"
    )

    print(candidate["details"])


print("\nLOWEST 2 CANDIDATES")


for candidate in worst_2:

    print(
        candidate["name"],
        "-",
        candidate["score"],
        "%"
    )

    print(candidate["details"])