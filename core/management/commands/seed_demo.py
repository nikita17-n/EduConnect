"""
Seed EduConnect with realistic demo content.

Usage:
    python manage.py seed_demo

The command is safe to run more than once: records are updated in place and
images are only copied when the related database field is empty.
"""

from __future__ import annotations

import textwrap
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import StudentProfile
from admissions.models import AdmissionEnquiry
from core.models import ContactMessage, SiteSettings, Testimonial
from courses.models import Course, CourseCategory, CourseModule, LearningOutcome
from faculty.models import Faculty

User = get_user_model()

SEED_ROOT = Path(settings.BASE_DIR) / "static" / "images" / "seed"


def clean(text: str) -> str:
    return textwrap.dedent(text).strip()


CATEGORIES = [
    {
        "name": "Technology",
        "slug": "technology",
        "description": "Software engineering, programming and modern web development.",
        "icon": "code-2",
        "order": 1,
    },
    {
        "name": "Data & AI",
        "slug": "data-ai",
        "description": "Data science, machine learning and applied artificial intelligence.",
        "icon": "database",
        "order": 2,
    },
    {
        "name": "Design",
        "slug": "design",
        "description": "Product design, visual communication and creative craft.",
        "icon": "palette",
        "order": 3,
    },
    {
        "name": "Business",
        "slug": "business",
        "description": "Marketing, analytics and the skills behind commercial growth.",
        "icon": "briefcase",
        "order": 4,
    },
    {
        "name": "Cloud & Security",
        "slug": "cloud-security",
        "description": "Cloud platforms, DevOps and defensive cyber security.",
        "icon": "shield-check",
        "order": 5,
    },
]

FACULTY = [
    {
        "name": "Priya Sharma",
        "slug": "priya-sharma",
        "designation": "Design Director & UX Mentor",
        "qualification": "M.Des, IIT Bombay · B.Des, NID Ahmedabad",
        "experience_years": 11,
        "specialization": "UI/UX design, Design systems, Product strategy, Research",
        "email": "priya.sharma@educonnect.in",
        "photo": "priya-sharma.jpg",
        "order": 1,
        "bio": clean(
            """
            Priya is a product designer and design educator who has spent more than a
            decade turning complex problems into clear, human-centred experiences. She
            has led design teams at consumer startups and enterprise product companies,
            and brings that studio practice into every classroom.

            Her teaching focuses on the thinking behind the pixels: understanding users,
            framing the right problem, and communicating decisions with confidence. Priya
            mentors learners through portfolio reviews and helps them present work the way
            hiring teams actually evaluate it.
            """
        ),
    },
    {
        "name": "Rahul Verma",
        "slug": "rahul-verma",
        "designation": "Lead Software Engineer & Programme Mentor",
        "qualification": "B.Tech Computer Science, IIT Delhi",
        "experience_years": 12,
        "specialization": "Full-stack development, Python, JavaScript, System design",
        "email": "rahul.verma@educonnect.in",
        "photo": "rahul-verma.jpg",
        "order": 2,
        "bio": clean(
            """
            Rahul has built and scaled web platforms for fintech, education and commerce
            teams. He enjoys the moment a learner moves from copying code to designing a
            solution of their own, and structures his sessions around that shift.

            In his programmes, Rahul pairs strong fundamentals with modern tooling. Learners
            ship real features, review each other's code and learn how production systems
            are tested, deployed and maintained.
            """
        ),
    },
    {
        "name": "Dr. Ananya Iyer",
        "slug": "ananya-iyer",
        "designation": "Principal Data Scientist & AI Mentor",
        "qualification": "Ph.D. Machine Learning, IISc Bangalore · M.Sc. Statistics",
        "experience_years": 9,
        "specialization": "Machine learning, Python, Statistics, Data storytelling",
        "email": "ananya.iyer@educonnect.in",
        "photo": "ananya-iyer.jpg",
        "order": 3,
        "bio": clean(
            """
            Ananya is a data scientist who has worked across healthcare, retail and
            financial services. Her work sits at the intersection of rigorous modelling
            and clear communication — a combination she considers essential for anyone
            who wants to create impact with data.

            She teaches learners to ask better questions before reaching for a model, to
            validate their assumptions, and to explain findings to people who will never
            read a notebook. Her capstone projects are drawn from messy, real-world data.
            """
        ),
    },
    {
        "name": "Arjun Mehta",
        "slug": "arjun-mehta",
        "designation": "Cloud & DevOps Architect",
        "qualification": "B.Tech Information Technology, NIT Trichy · AWS Solutions Architect",
        "experience_years": 10,
        "specialization": "AWS, Kubernetes, CI/CD, Infrastructure as code",
        "email": "arjun.mehta@educonnect.in",
        "photo": "arjun-mehta.jpg",
        "order": 4,
        "bio": clean(
            """
            Arjun has spent a decade helping engineering teams ship software safely and
            repeatedly. He has led platform and reliability initiatives in high-growth
            SaaS companies and now teaches the practices that make deployment feel boring
            in the best possible way.

            His labs are hands-on from the first session. Learners provision real cloud
            infrastructure, containerise applications, build pipelines and learn how to
            diagnose failures when systems inevitably misbehave.
            """
        ),
    },
    {
        "name": "Neha Kapoor",
        "slug": "neha-kapoor",
        "designation": "Marketing & Business Strategist",
        "qualification": "MBA, IIM Indore · B.Com (Hons.), Delhi University",
        "experience_years": 8,
        "specialization": "Digital marketing, Growth strategy, Analytics, Brand",
        "email": "neha.kapoor@educonnect.in",
        "photo": "neha-kapoor.jpg",
        "order": 5,
        "bio": clean(
            """
            Neha has led marketing and growth programmes for consumer brands and B2B
            software companies. She is known for connecting creative ideas to commercial
            outcomes, and for teaching marketers to read numbers without losing sight of
            the customer.

            Her classes combine live campaign work, analytics exercises and honest
            critique. Learners leave with a portfolio of work and a repeatable process
            they can use in their first marketing role.
            """
        ),
    },
    {
        "name": "Vikram Singh",
        "slug": "vikram-singh",
        "designation": "Cyber Security Specialist & Lab Instructor",
        "qualification": "B.Tech Computer Science · OSCP · CISSP",
        "experience_years": 13,
        "specialization": "Ethical hacking, Network security, Cloud security, Incident response",
        "email": "vikram.singh@educonnect.in",
        "photo": "vikram-singh.jpg",
        "order": 6,
        "bio": clean(
            """
            Vikram is a security practitioner who has worked on penetration testing,
            incident response and security engineering programmes for banks and technology
            companies. He believes good security education should be practical, ethical and
            grounded in how attackers actually operate.

            His labs use isolated environments where learners can experiment safely. Along
            with technical skills, Vikram emphasises documentation, responsible disclosure
            and the communication skills that make security recommendations land.
            """
        ),
    },
]

COURSES = [
    {
        "category": "technology",
        "instructor": "rahul-verma",
        "code": "EC-PY101",
        "title": "Python Programming",
        "slug": "python-programming",
        "level": "beginner",
        "mode": "hybrid",
        "duration": "3 months · 3 classes per week",
        "fee": 18999,
        "seats": 24,
        "featured": False,
        "image": "python-programming.jpg",
        "starts_in": 18,
        "short_description": "Go from your first line of code to confident, practical Python for automation, data and web projects.",
        "description": clean(
            """
            Python is the language behind many of the tools and products we use every day.
            This programme gives you a calm, structured introduction to programming, then
            takes you into the practical work of using Python to solve real problems.

            You will learn by writing code from the first session. Along the way, you will
            build small command-line tools, work with files and APIs, and finish with a
            project that demonstrates how you think as much as what you know.
            """
        ),
        "certification": "EduConnect Python Programming certificate",
        "modules": [
            ("Foundations of Python", "Weeks 1–3", """
                Variables, data types and expressions
                Conditionals and loops
                Functions, arguments and return values
                Writing readable code with meaningful names
                Debugging with print statements and breakpoints
            """),
            ("Working with data", "Weeks 4–6", """
                Lists, tuples, dictionaries and sets
                List comprehensions and generator patterns
                Reading and writing CSV and JSON files
                Handling errors with exceptions
                Introduction to modules and virtual environments
            """),
            ("APIs and automation", "Weeks 7–9", """
                Making HTTP requests with Python
                Consuming and shaping JSON APIs
                Automating repetitive file tasks
                Scheduling scripts and logging results
                Project structure and basic testing
            """),
            ("Capstone: build a real tool", "Weeks 10–12", """
                Scoping a useful automation project
                Designing the data flow
                Building and refactoring the tool
                Writing documentation and a short demo
                Presenting your work for feedback
            """),
        ],
        "outcomes": [
            "Write clean Python programs using functions, loops and core data structures.",
            "Read and transform data from CSV, JSON and web APIs.",
            "Automate repetitive tasks with scripts you can maintain and reuse.",
            "Debug problems methodically instead of relying on trial and error.",
            "Present a working Python project with clear documentation.",
        ],
    },
    {
        "category": "technology",
        "instructor": "rahul-verma",
        "code": "EC-FS201",
        "title": "Full-Stack Web Development",
        "slug": "full-stack-web-development",
        "level": "intermediate",
        "mode": "hybrid",
        "duration": "6 months · 3 classes per week",
        "fee": 64999,
        "seats": 18,
        "featured": True,
        "image": "full-stack-web-development.jpg",
        "starts_in": 25,
        "short_description": "Build production-ready web applications from database to interface with Python, Django and modern JavaScript.",
        "description": clean(
            """
            This is a comprehensive, project-led programme for people who want to build
            real web applications rather than follow isolated tutorials. You will work
            across the stack: data modelling, server-side logic, APIs, front-end behaviour
            and deployment.

            The course is deliberately practical. Each module ends with a working feature,
            and the final months are devoted to a capstone product that you design, build
            and present to a review panel.
            """
        ),
        "certification": "EduConnect Full-Stack Web Development certificate",
        "modules": [
            ("Web foundations", "Weeks 1–4", """
                How the web works: requests, responses and HTTP
                Semantic HTML and accessible document structure
                CSS layout with Flexbox and Grid
                Responsive design and mobile-first thinking
                Version control and collaborative Git workflows
            """),
            ("Front-end interaction", "Weeks 5–9", """
                Modern JavaScript fundamentals
                DOM manipulation and event handling
                Fetching and rendering API data
                Form validation and user feedback
                Component thinking without unnecessary complexity
            """),
            ("Django and the server", "Weeks 10–15", """
                Django project structure and request lifecycle
                Models, migrations and the ORM
                Authentication, permissions and sessions
                Building forms and handling CSRF safely
                Testing views and core application logic
            """),
            ("APIs, data and deployment", "Weeks 16–21", """
                Designing clean REST endpoints
                PostgreSQL fundamentals and query optimisation
                Environment configuration and secrets
                Static files, media and production settings
                Deploying and monitoring a live application
            """),
            ("Capstone product", "Weeks 22–24", """
                Product planning and scope management
                Building iteratively with weekly demos
                Code review and refactoring
                Automated testing and deployment
                Final presentation and portfolio packaging
            """),
        ],
        "outcomes": [
            "Build and deploy a complete web application with Django and PostgreSQL.",
            "Design relational data models and write efficient queries through the ORM.",
            "Create accessible, responsive interfaces with HTML, CSS and JavaScript.",
            "Implement authentication, forms, validation and secure request handling.",
            "Ship a portfolio-ready capstone with tests, documentation and a live demo.",
        ],
    },
    {
        "category": "data-ai",
        "instructor": "ananya-iyer",
        "code": "EC-DS301",
        "title": "Data Science & Artificial Intelligence",
        "slug": "data-science-and-ai",
        "level": "intermediate",
        "mode": "online",
        "duration": "6 months · 3 classes per week",
        "fee": 69999,
        "seats": 20,
        "featured": True,
        "image": "data-science-and-ai.jpg",
        "starts_in": 30,
        "short_description": "Learn to turn messy data into clear insight and build machine-learning solutions that hold up in the real world.",
        "description": clean(
            """
            Data science is more than fitting a model. It is the discipline of asking the
            right question, preparing trustworthy data, choosing an appropriate method and
            communicating what the result actually means.

            This programme covers the full analytical workflow, from Python and statistics
            to machine learning and modern AI tooling. You will work with realistic
            datasets, present findings to non-technical audiences and complete a capstone
            that demonstrates end-to-end thinking.
            """
        ),
        "certification": "EduConnect Data Science & AI certificate",
        "modules": [
            ("Python and statistical thinking", "Weeks 1–5", """
                Python for analysis: NumPy and pandas
                Descriptive statistics and distributions
                Probability, sampling and uncertainty
                Hypothesis testing in practice
                Exploratory data analysis workflows
            """),
            ("Preparing real-world data", "Weeks 6–10", """
                Cleaning missing, inconsistent and duplicated data
                Feature engineering and transformation
                SQL for analysis and reporting
                Joining datasets without losing meaning
                Building reproducible analysis notebooks
            """),
            ("Machine learning foundations", "Weeks 11–16", """
                Regression and classification models
                Train, validation and test splits
                Bias, variance and model selection
                Evaluation metrics that match the problem
                Interpreting models responsibly
            """),
            ("Applied AI and communication", "Weeks 17–21", """
                Working with text and embedding models
                Introduction to large language model workflows
                Prompting, retrieval and evaluation basics
                Visualisation and data storytelling
                Presenting recommendations to stakeholders
            """),
            ("Capstone: insight to solution", "Weeks 22–24", """
                Framing a real business or social question
                Sourcing and validating the data
                Building and evaluating a solution
                Writing an executive summary
                Final demo and peer review
            """),
        ],
        "outcomes": [
            "Explore, clean and prepare realistic datasets with Python and SQL.",
            "Select and evaluate machine-learning models appropriate to a problem.",
            "Interpret model performance and communicate limitations honestly.",
            "Use modern AI tools thoughtfully within a wider analytical workflow.",
            "Deliver an end-to-end data project with clear visual and written insight.",
        ],
    },
    {
        "category": "cloud-security",
        "instructor": "vikram-singh",
        "code": "EC-CS401",
        "title": "Cyber Security",
        "slug": "cyber-security",
        "level": "intermediate",
        "mode": "hybrid",
        "duration": "5 months · 3 classes per week",
        "fee": 59999,
        "seats": 16,
        "featured": False,
        "image": "cyber-security.jpg",
        "starts_in": 35,
        "short_description": "Understand how attackers think, learn ethical testing techniques and build practical defences for modern systems.",
        "description": clean(
            """
            Security is a way of thinking, not a checklist. This programme introduces the
            principles behind secure systems and gives you hands-on experience in isolated
            lab environments where you can test, break and fix real configurations safely.

            You will cover networking, web application security, defensive monitoring and
            cloud identity. The emphasis throughout is on ethical practice, clear reporting
            and helping teams make better decisions rather than chasing tools.
            """
        ),
        "certification": "EduConnect Cyber Security certificate",
        "modules": [
            ("Networks and security foundations", "Weeks 1–4", """
                TCP/IP, DNS, HTTP and common protocols
                Encryption, hashing and certificates
                Authentication and access control
                Threat modelling and risk language
                Setting up a safe lab environment
            """),
            ("Ethical hacking essentials", "Weeks 5–10", """
                Reconnaissance and asset discovery
                Web application vulnerabilities
                Injection, broken access control and XSS
                Password security and brute-force defences
                Responsible disclosure and documentation
            """),
            ("Defensive security", "Weeks 11–15", """
                Logging, monitoring and alert design
                Incident response fundamentals
                Hardening operating systems and services
                Patch and vulnerability management
                Writing findings that drive action
            """),
            ("Cloud and identity security", "Weeks 16–19", """
                Shared responsibility in cloud platforms
                Identity and permission boundaries
                Securing storage, networks and secrets
                Container and CI/CD security basics
                Capstone threat assessment
            """),
            ("Capstone: security assessment", "Weeks 20–22", """
                Scoping an authorised assessment
                Testing within defined boundaries
                Evidence collection and screenshots
                Producing a professional report
                Presenting remediation priorities
            """),
        ],
        "outcomes": [
            "Explain core network, application and cloud security concepts.",
            "Perform authorised reconnaissance and web security testing in a lab.",
            "Identify common vulnerabilities and recommend practical remediation.",
            "Use logs and monitoring concepts to support defensive response.",
            "Write a clear, ethical security assessment for a technical audience.",
        ],
    },
    {
        "category": "cloud-security",
        "instructor": "arjun-mehta",
        "code": "EC-CD501",
        "title": "Cloud Computing & DevOps",
        "slug": "cloud-computing-devops",
        "level": "intermediate",
        "mode": "online",
        "duration": "5 months · 3 classes per week",
        "fee": 54999,
        "seats": 20,
        "featured": False,
        "image": "cloud-computing-devops.jpg",
        "starts_in": 28,
        "short_description": "Design, automate and operate cloud infrastructure with AWS, containers, CI/CD and infrastructure as code.",
        "description": clean(
            """
            Modern software teams depend on systems that can be deployed safely, observed
            clearly and recovered quickly. This programme teaches the practical foundations
            of cloud engineering and DevOps through a sequence of increasingly realistic
            labs.

            You will work with Linux, AWS, Docker, Kubernetes and Terraform, and you will
            build a deployment pipeline from scratch. The goal is not to memorise services,
            but to understand the trade-offs behind reliable delivery.
            """
        ),
        "certification": "EduConnect Cloud Computing & DevOps certificate",
        "modules": [
            ("Linux and networking for the cloud", "Weeks 1–4", """
                Linux filesystem, permissions and processes
                Shell scripting for repeatable tasks
                DNS, load balancing and network boundaries
                SSH, keys and secure access
                Cloud cost and region fundamentals
            """),
            ("AWS core services", "Weeks 5–9", """
                Compute, storage and managed databases
                Virtual networks and security groups
                Identity and access management
                Monitoring, logging and alarms
                Designing a resilient small architecture
            """),
            ("Containers and orchestration", "Weeks 10–14", """
                Building efficient Docker images
                Container networking and volumes
                Kubernetes pods, services and deployments
                Configuration and secrets management
                Health checks and rolling updates
            """),
            ("CI/CD and infrastructure as code", "Weeks 15–18", """
                Automated testing in a pipeline
                Build, release and deployment stages
                Terraform fundamentals and state
                Environment promotion strategies
                Rollback and incident basics
            """),
            ("Capstone: production-ready deployment", "Weeks 19–22", """
                Architecture and cost planning
                Provisioning infrastructure as code
                Containerising and deploying an application
                Adding monitoring and alerts
                Runbook, demo and retrospective
            """),
        ],
        "outcomes": [
            "Provision and manage core AWS infrastructure securely.",
            "Containerise applications and deploy them with Kubernetes.",
            "Build a CI/CD pipeline that tests and releases software automatically.",
            "Describe infrastructure with Terraform and manage safe changes.",
            "Design a monitored, resilient deployment and document its operations.",
        ],
    },
    {
        "category": "design",
        "instructor": "priya-sharma",
        "code": "EC-UX601",
        "title": "UI/UX Product Design",
        "slug": "ui-ux-product-design",
        "level": "beginner",
        "mode": "hybrid",
        "duration": "4 months · 2 classes per week",
        "fee": 44999,
        "seats": 22,
        "featured": True,
        "image": "ui-ux-product-design.jpg",
        "starts_in": 21,
        "short_description": "Design digital products people can actually use — from research and wireframes to polished interfaces and a strong portfolio.",
        "description": clean(
            """
            Good product design starts with understanding people and ends with a solution
            that feels obvious. This programme teaches the full design process in a
            supportive studio format, with regular critique and plenty of making.

            You will research a real problem, map user journeys, prototype interactions
            and build a coherent visual system in Figma. The final weeks focus on turning
            your work into a portfolio story that shows how you think, not just what you
            made.
            """
        ),
        "certification": "EduConnect UI/UX Product Design certificate",
        "modules": [
            ("Design foundations", "Weeks 1–3", """
                Visual hierarchy, spacing and layout
                Typography, colour and contrast
                Accessibility and inclusive design
                Interface patterns and affordances
                Figma workspace and component basics
            """),
            ("Understanding users", "Weeks 4–6", """
                Framing a design problem
                Interviews and observation
                Personas, journey maps and insight synthesis
                Information architecture
                Low-fidelity sketching and wireframes
            """),
            ("Interaction and prototyping", "Weeks 7–10", """
                Interaction design principles
                Building clickable prototypes
                Usability testing and iteration
                Design critique and feedback
                Responsive and mobile patterns
            """),
            ("Design systems and handoff", "Weeks 11–13", """
                Components, variants and tokens
                Creating a small design system
                Developer handoff and documentation
                Design QA and implementation review
                Working with product and engineering
            """),
            ("Portfolio capstone", "Weeks 14–16", """
                Choosing and framing a case study
                Showing process without clutter
                Presenting decisions and trade-offs
                Portfolio review and feedback
                Final showcase
            """),
        ],
        "outcomes": [
            "Run lightweight user research and turn findings into design direction.",
            "Create wireframes, prototypes and polished responsive interfaces in Figma.",
            "Apply accessibility, typography, colour and layout principles confidently.",
            "Build and document a reusable component system.",
            "Present a complete UX case study in a portfolio-ready format.",
        ],
    },
    {
        "category": "design",
        "instructor": "priya-sharma",
        "code": "EC-GD701",
        "title": "Graphic Design",
        "slug": "graphic-design",
        "level": "beginner",
        "mode": "on-campus",
        "duration": "3 months · 2 classes per week",
        "fee": 29999,
        "seats": 24,
        "featured": False,
        "image": "graphic-design.jpg",
        "starts_in": 14,
        "short_description": "Build a strong visual foundation and create brand, print and digital work with confidence and craft.",
        "description": clean(
            """
            This hands-on programme is for people who want to make things look and feel
            right — and understand why. You will study the building blocks of visual
            communication and apply them across brand identity, print and digital formats.

            Classes are studio-style: short demonstrations, focused exercises and honest
            critique. By the end, you will have a cohesive body of work and a repeatable
            process for taking a brief from first idea to finished artwork.
            """
        ),
        "certification": "EduConnect Graphic Design certificate",
        "modules": [
            ("Design principles", "Weeks 1–3", """
                Composition, balance and alignment
                Contrast, repetition and proximity
                Working with grids
                Shape, image and negative space
                Giving and receiving critique
            """),
            ("Typography and colour", "Weeks 4–6", """
                Type anatomy and classification
                Pairing typefaces with purpose
                Hierarchy and editorial layout
                Colour theory and accessibility
                Building a visual mood
            """),
            ("Brand identity", "Weeks 7–9", """
                Reading a creative brief
                Research and visual territories
                Logo design and iteration
                Colour, type and imagery systems
                Brand guidelines basics
            """),
            ("Digital and print assets", "Weeks 10–12", """
                Social and campaign layouts
                Preparing files for print
                Exporting for web and mobile
                Consistency across touchpoints
                Portfolio presentation
            """),
        ],
        "outcomes": [
            "Apply core composition, typography and colour principles to real briefs.",
            "Develop a visual identity from research through to final guidelines.",
            "Prepare accurate files for both digital and print production.",
            "Articulate design decisions clearly during critique and presentations.",
            "Assemble a coherent portfolio of brand and campaign work.",
        ],
    },
    {
        "category": "business",
        "instructor": "neha-kapoor",
        "code": "EC-DM801",
        "title": "Digital Marketing",
        "slug": "digital-marketing",
        "level": "beginner",
        "mode": "hybrid",
        "duration": "4 months · 2 classes per week",
        "fee": 34999,
        "seats": 26,
        "featured": False,
        "image": "digital-marketing.jpg",
        "starts_in": 16,
        "short_description": "Plan, run and measure campaigns across search, social and email — with a portfolio that proves you can deliver.",
        "description": clean(
            """
            Digital marketing rewards people who can connect creative ideas to measurable
            outcomes. This programme covers the strategy, craft and analytics behind modern
            marketing, with live exercises that take you from brief to campaign report.

            You will build a content plan, set up search and social campaigns, write email
            journeys and learn to read the numbers without losing the human story. The
            final project is a complete campaign proposal and performance review.
            """
        ),
        "certification": "EduConnect Digital Marketing certificate",
        "modules": [
            ("Strategy and audience", "Weeks 1–3", """
                Understanding customers and markets
                Positioning and value propositions
                Channel selection and funnel design
                Goal setting and measurement plans
                Ethical marketing and consent
            """),
            ("Content and search", "Weeks 4–6", """
                Content strategy and editorial calendars
                SEO fundamentals and keyword intent
                On-page and technical basics
                Writing for web and social
                Building a content portfolio piece
            """),
            ("Paid media and email", "Weeks 7–9", """
                Campaign structure and targeting
                Creative testing and iteration
                Budgets, bidding and pacing
                Email list health and automation
                Landing page conversion basics
            """),
            ("Analytics and optimisation", "Weeks 10–12", """
                Setting up meaningful tracking
                Reading dashboards and attribution
                Cohort and funnel analysis
                A/B testing without fooling yourself
                Reporting to stakeholders
            """),
            ("Capstone campaign", "Weeks 13–16", """
                Researching a real brand challenge
                Building an integrated campaign plan
                Creating sample assets
                Defining measurement and budget
                Presenting the strategy and results framework
            """),
        ],
        "outcomes": [
            "Build a marketing strategy grounded in audience insight and clear goals.",
            "Plan and produce content for search, social and email channels.",
            "Set up and evaluate paid campaigns with sensible budgets and tracking.",
            "Interpret marketing analytics and communicate performance clearly.",
            "Present an integrated campaign proposal with measurable outcomes.",
        ],
    },
    {
        "category": "business",
        "instructor": "neha-kapoor",
        "code": "EC-BA901",
        "title": "Business Analytics",
        "slug": "business-analytics",
        "level": "intermediate",
        "mode": "online",
        "duration": "4 months · 2 classes per week",
        "fee": 39999,
        "seats": 25,
        "featured": False,
        "image": "business-analytics.jpg",
        "starts_in": 23,
        "short_description": "Use data to make better commercial decisions — from SQL and spreadsheets to dashboards and forecasting.",
        "description": clean(
            """
            Business analytics is the bridge between raw data and the decisions a company
            needs to make. This programme is designed for graduates and professionals who
            want to work confidently with numbers, tools and stakeholders.

            You will move from spreadsheet fluency into SQL, visualisation and forecasting,
            always anchored to a business question. Case studies from marketing, operations
            and finance give you practice in translating analysis into a recommendation
            that a busy manager can act on.
            """
        ),
        "certification": "EduConnect Business Analytics certificate",
        "modules": [
            ("Business and data fundamentals", "Weeks 1–3", """
                How businesses create and measure value
                Key metrics across functions
                Data quality and governance basics
                Framing an analytical question
                Spreadsheet modelling discipline
            """),
            ("SQL and data preparation", "Weeks 4–7", """
                Relational data and table design
                SELECT, joins, aggregation and subqueries
                Cleaning and validating query results
                Working with dates and cohorts
                Building a reusable analysis dataset
            """),
            ("Visualisation and dashboards", "Weeks 8–11", """
                Choosing the right chart
                Dashboard structure and hierarchy
                Designing for decision-making
                Accessible and honest visuals
                Presenting insights with narrative
            """),
            ("Forecasting and experimentation", "Weeks 12–14", """
                Trends, seasonality and simple forecasts
                Scenario and sensitivity analysis
                A/B test interpretation
                Common analytical traps
                Making recommendations under uncertainty
            """),
            ("Capstone: decision memo", "Weeks 15–16", """
                Selecting a business case
                Preparing and analysing the data
                Building a dashboard or model
                Writing a one-page decision memo
                Presenting to a mock leadership panel
            """),
        ],
        "outcomes": [
            "Translate a business question into a clear analytical plan.",
            "Query and prepare data using SQL and spreadsheets.",
            "Build dashboards that support fast, informed decisions.",
            "Produce simple forecasts and interpret experiments responsibly.",
            "Communicate findings as a concise, actionable business recommendation.",
        ],
    },
]

TESTIMONIALS = [
    {
        "student_name": "Riya Malhotra",
        "role": "Software Engineer at TechNova",
        "course": "full-stack-web-development",
        "quote": (
            "I came in knowing a little HTML and left with a deployed product I was proud "
            "to show. The weekly code reviews were uncomfortable in the best way — they "
            "changed how I think about building software."
        ),
        "rating": 5,
        "is_featured": True,
        "order": 1,
    },
    {
        "student_name": "Karan Sethi",
        "role": "Data Analyst at Finlytics",
        "course": "data-science-and-ai",
        "quote": (
            "What stood out was how much time we spent on the messy parts: cleaning data, "
            "checking assumptions, explaining results. That is exactly what my job looks "
            "like now, and I felt prepared for it."
        ),
        "rating": 5,
        "is_featured": True,
        "order": 2,
    },
    {
        "student_name": "Simran Kaur",
        "role": "Product Designer at Lumen Labs",
        "course": "ui-ux-product-design",
        "quote": (
            "The portfolio sessions were worth the fee on their own. Priya helped me turn "
            "a pile of screens into a story about decisions and impact. I had two "
            "interviews within a month of finishing."
        ),
        "rating": 5,
        "is_featured": True,
        "order": 3,
    },
    {
        "student_name": "Aditya Rao",
        "role": "Cloud Engineer at NimbusOne",
        "course": "cloud-computing-devops",
        "quote": (
            "The labs were real. We broke things, read logs and fixed them together. I "
            "walked into my current role already comfortable with pipelines and "
            "infrastructure as code."
        ),
        "rating": 5,
        "is_featured": False,
        "order": 4,
    },
    {
        "student_name": "Meera Joshi",
        "role": "Marketing Lead at Brightside",
        "course": "digital-marketing",
        "quote": (
            "Neha pushed us to make every creative decision earn its place. I finally "
            "understand how to connect a campaign idea to the numbers that matter — and "
            "how to explain that to a leadership team."
        ),
        "rating": 5,
        "is_featured": False,
        "order": 5,
    },
    {
        "student_name": "Farhan Ali",
        "role": "Business Analyst at Northbridge Consulting",
        "course": "business-analytics",
        "quote": (
            "The course gave me a repeatable way to approach ambiguous problems. The SQL "
            "practice and the decision-memo format are things I use almost every week."
        ),
        "rating": 4,
        "is_featured": False,
        "order": 6,
    },
]

DEMO_ENQUIRIES = [
    {
        "reference": "EC-DEMO001",
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@example.com",
        "phone": "+91 98100 11223",
        "course": "data-science-and-ai",
        "qualification": "bachelors",
        "message": (
            "I am a recent commerce graduate looking to move into analytics. Could you "
            "share the weekend batch schedule and whether the fee can be paid in parts?"
        ),
        "status": "new",
        "days_ago": 1,
        "source_page": "http://127.0.0.1:8000/courses/data-science-and-ai/",
    },
    {
        "reference": "EC-DEMO002",
        "full_name": "Ishita Menon",
        "email": "ishita.menon@example.com",
        "phone": "+91 99220 44556",
        "course": "ui-ux-product-design",
        "qualification": "professional",
        "message": (
            "I work as a front-end developer and want to strengthen my product design "
            "skills. Is the programme suitable for someone with no formal design degree?"
        ),
        "status": "contacted",
        "days_ago": 4,
        "source_page": "http://127.0.0.1:8000/courses/ui-ux-product-design/",
    },
    {
        "reference": "EC-DEMO003",
        "full_name": "Rohan Gupta",
        "email": "rohan.gupta@example.com",
        "phone": "+91 98765 33444",
        "course": "full-stack-web-development",
        "qualification": "high-school",
        "message": (
            "I have just finished class 12 and want to become a web developer. Please "
            "guide me on the admission process and the next available batch."
        ),
        "status": "enrolled",
        "days_ago": 9,
        "source_page": "http://127.0.0.1:8000/admissions/enquiry/",
    },
    {
        "reference": "EC-DEMO004",
        "full_name": "Sneha Pillai",
        "email": "sneha.pillai@example.com",
        "phone": "+91 97000 77889",
        "course": "cyber-security",
        "qualification": "masters",
        "message": (
            "I am evaluating security programmes for a career switch. Do you provide "
            "lab access outside class hours and any support with placement?"
        ),
        "status": "closed",
        "days_ago": 16,
        "source_page": "http://127.0.0.1:8000/courses/cyber-security/",
    },
]

DEMO_MESSAGES = [
    {
        "name": "Devika Nair",
        "email": "devika.nair@example.com",
        "phone": "+91 98201 22334",
        "subject": "Corporate training enquiry",
        "message": (
            "We are a 40-person product team interested in a short data-literacy "
            "workshop. Could you share options for an on-site programme in Bengaluru?"
        ),
        "status": "new",
        "days_ago": 2,
    },
    {
        "name": "Nikhil Bose",
        "email": "nikhil.bose@example.com",
        "phone": "",
        "subject": "Certificate verification",
        "message": (
            "I completed the Digital Marketing programme in 2024 and need to verify my "
            "certificate for a prospective employer. What details should I share?"
        ),
        "status": "read",
        "days_ago": 5,
    },
    {
        "name": "Ayesha Khan",
        "email": "ayesha.khan@example.com",
        "phone": "+91 99887 66554",
        "subject": "Campus visit request",
        "message": (
            "My daughter is interested in the design programmes. Can we visit the campus "
            "this Saturday to meet the faculty and see the studios?"
        ),
        "status": "replied",
        "days_ago": 11,
    },
    {
        "name": "Sanjay Patel",
        "email": "sanjay.patel@example.com",
        "phone": "+91 90909 12121",
        "subject": "Fee receipt",
        "message": (
            "I paid the second instalment for the Cloud Computing programme last week but "
            "have not received a receipt yet. Could you please check?"
        ),
        "status": "closed",
        "days_ago": 19,
    },
]


class Command(BaseCommand):
    help = "Create demo categories, faculty, courses, testimonials and sample enquiries."

    def add_arguments(self, parser):
        parser.add_argument(
            "--quiet",
            action="store_true",
            help="Only print the final summary.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        quiet = options["quiet"]
        self.log = self.stdout.write if not quiet else (lambda *a, **k: None)

        categories = self._seed_categories()
        faculty = self._seed_faculty()
        courses = self._seed_courses(categories, faculty)
        self._seed_settings()
        self._seed_testimonials(courses)
        self._seed_users(courses)
        self._seed_enquiries(courses)
        self._seed_messages()
        self._summary(courses)

    # ------------------------------------------------------------------ helpers
    def _attach_image(self, instance, field_name, source_name, folder):
        """Copy a seed image into the media storage if the field is empty."""
        field = getattr(instance, field_name)
        if field:
            return False
        source = SEED_ROOT / folder / source_name
        if not source.exists():
            self.log(f"  ! Missing seed image: {source}")
            return False
        with source.open("rb") as handle:
            field.save(source_name, ContentFile(handle.read()), save=True)
        return True

    def _seed_categories(self):
        result = {}
        for data in CATEGORIES:
            category, _ = CourseCategory.objects.update_or_create(
                slug=data["slug"],
                defaults={
                    "name": data["name"],
                    "description": data["description"],
                    "icon": data["icon"],
                    "order": data["order"],
                    "is_active": True,
                },
            )
            result[data["slug"]] = category
        self.log(f"  - {len(result)} course categories")
        return result

    def _seed_faculty(self):
        result = {}
        for data in FACULTY:
            payload = {key: value for key, value in data.items() if key != "photo"}
            member, _ = Faculty.objects.update_or_create(
                slug=data["slug"],
                defaults={**payload, "is_active": True},
            )
            self._attach_image(member, "photo", data["photo"], "faculty")
            result[data["slug"]] = member
        self.log(f"  - {len(result)} faculty profiles")
        return result

    def _seed_courses(self, categories, faculty):
        result = {}
        now = timezone.now()
        for index, data in enumerate(COURSES):
            course, _ = Course.objects.update_or_create(
                slug=data["slug"],
                defaults={
                    "code": data["code"],
                    "title": data["title"],
                    "category": categories[data["category"]],
                    "instructor": faculty[data["instructor"]],
                    "short_description": data["short_description"],
                    "description": data["description"],
                    "duration": data["duration"],
                    "fee": data["fee"],
                    "level": data["level"],
                    "mode": data["mode"],
                    "certification": data["certification"],
                    "start_date": (now + timedelta(days=data["starts_in"])).date(),
                    "seats_available": data["seats"],
                    "is_featured": data["featured"],
                    "is_active": True,
                },
            )
            self._attach_image(course, "image", data["image"], "courses")

            course.modules.all().delete()
            course.outcomes.all().delete()
            CourseModule.objects.bulk_create(
                [
                    CourseModule(
                        course=course,
                        title=title,
                        duration=duration,
                        topics=clean(topics),
                        order=order,
                    )
                    for order, (title, duration, topics) in enumerate(
                        data["modules"], start=1
                    )
                ]
            )
            LearningOutcome.objects.bulk_create(
                [
                    LearningOutcome(course=course, text=text, order=order)
                    for order, text in enumerate(data["outcomes"], start=1)
                ]
            )

            # Stagger creation dates so "newest first" ordering is meaningful.
            Course.objects.filter(pk=course.pk).update(
                created_at=now - timedelta(days=(len(COURSES) - index) * 6)
            )
            result[data["slug"]] = course

        self.log(f"  - {len(result)} courses with syllabus and outcomes")
        return result

    def _seed_settings(self):
        SiteSettings.objects.update_or_create(
            pk=1,
            defaults={
                "site_name": "EduConnect",
                "tagline": "Learn today. Lead tomorrow.",
                "short_about": (
                    "EduConnect is a career-focused learning institute helping ambitious "
                    "learners build practical, industry-ready skills through expert "
                    "mentorship, real projects and dedicated career support."
                ),
                "email": "hello@educonnect.in",
                "admissions_email": "admissions@educonnect.in",
                "phone": "+91 98765 43210",
                "phone_secondary": "+91 11 4567 8900",
                "address": "3rd Floor, Knowledge Park, Sector 18, New Delhi 110001",
                "office_hours": "Mon – Sat, 9:00 AM – 7:00 PM",
                "established_year": 2012,
                "students_trained": 12500,
                "alumni_count": 9800,
                "facebook_url": "https://www.facebook.com/",
                "instagram_url": "https://www.instagram.com/",
                "linkedin_url": "https://www.linkedin.com/",
                "youtube_url": "https://www.youtube.com/",
                "x_url": "https://x.com/",
                "google_maps_url": (
                    "https://www.google.com/maps/search/?api=1&query="
                    "Knowledge+Park+Sector+18+New+Delhi"
                ),
            },
        )
        self.log("  - Website settings")

    def _seed_testimonials(self, courses):
        for data in TESTIMONIALS:
            Testimonial.objects.update_or_create(
                student_name=data["student_name"],
                defaults={
                    "role": data["role"],
                    "course": courses[data["course"]],
                    "quote": data["quote"],
                    "rating": data["rating"],
                    "is_published": True,
                    "is_featured": data["is_featured"],
                    "order": data["order"],
                },
            )
        self.log(f"  - {len(TESTIMONIALS)} student testimonials")

    def _seed_users(self, courses):
        admin, created = User.objects.get_or_create(
            username="admin@educonnect.test",
            defaults={
                "email": "admin@educonnect.test",
                "first_name": "Site",
                "last_name": "Administrator",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("Admin@12345")
            admin.save()

        student, created = User.objects.get_or_create(
            username="student@educonnect.test",
            defaults={
                "email": "student@educonnect.test",
                "first_name": "Aarav",
                "last_name": "Sharma",
            },
        )
        if created:
            student.set_password("Student@12345")
            student.save()

        profile, _ = StudentProfile.objects.get_or_create(user=student)
        profile.phone = "+91 98100 11223"
        profile.qualification = "B.Com graduate · preparing for a data career"
        profile.interested_course = courses["data-science-and-ai"]
        profile.bio = (
            "I am building a career in data analytics and using my evenings to sharpen "
            "my Python and SQL skills. Currently exploring the Data Science & AI programme."
        )
        profile.receive_updates = True
        profile.save()

        self.log("  - Demo admin and student accounts")

    def _seed_enquiries(self, courses):
        now = timezone.now()
        for data in DEMO_ENQUIRIES:
            enquiry, _ = AdmissionEnquiry.objects.update_or_create(
                reference=data["reference"],
                defaults={
                    "full_name": data["full_name"],
                    "email": data["email"],
                    "phone": data["phone"],
                    "course": courses[data["course"]],
                    "qualification": data["qualification"],
                    "message": data["message"],
                    "consent": True,
                    "source_page": data["source_page"],
                    "status": data["status"],
                },
            )
            AdmissionEnquiry.objects.filter(pk=enquiry.pk).update(
                created_at=now - timedelta(days=data["days_ago"])
            )
        self.log(f"  - {len(DEMO_ENQUIRIES)} admission enquiries")

    def _seed_messages(self):
        now = timezone.now()
        for data in DEMO_MESSAGES:
            message, _ = ContactMessage.objects.update_or_create(
                email=data["email"],
                subject=data["subject"],
                defaults={
                    "name": data["name"],
                    "phone": data["phone"],
                    "message": data["message"],
                    "status": data["status"],
                },
            )
            ContactMessage.objects.filter(pk=message.pk).update(
                created_at=now - timedelta(days=data["days_ago"])
            )
        self.log(f"  - {len(DEMO_MESSAGES)} contact messages")

    def _summary(self, courses):
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("EduConnect demo data is ready."))
        self.stdout.write(
            f"  Courses: {Course.objects.filter(is_active=True).count()}  |  "
            f"Faculty: {Faculty.objects.filter(is_active=True).count()}  |  "
            f"Categories: {CourseCategory.objects.count()}"
        )
        self.stdout.write("")
        self.stdout.write("  Demo sign-in details (change before going live):")
        self.stdout.write("    Admin   admin@educonnect.test / Admin@12345")
        self.stdout.write("    Student student@educonnect.test / Student@12345")
        self.stdout.write("")
        self.stdout.write("  Run the site with: python manage.py runserver")

