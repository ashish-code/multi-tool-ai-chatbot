"""
Generate contrived data to demo Agent AI, MCP 
"""

import pandas as pd
import random
from faker import Faker
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import os

fake = Faker()

# Ensure consistent project IDs
def generate_projects(num=10):
    projects = []
    statuses = ['Planning', 'Active', 'Delayed', 'Completed']
    for i in range(1, num + 1):
        cost = random.randint(50000, 500000)
        profit = cost * random.uniform(0.1, 0.5)
        start_date = fake.date_between(start_date='-2y', end_date='today')
        end_date = fake.date_between(start_date=start_date, end_date='+1y')
        
        proj = {
            'project_id': f"PROJ-{i:03d}",
            'name': fake.catch_phrase(),
            'purpose': fake.sentence(),
            'status': random.choice(statuses),
            'team_size': random.randint(3, 8),
            'cost': cost,
            'profit': round(profit, 2),
            'start_date': start_date,
            'end_date': end_date,
            'last_updated': datetime.now() - timedelta(days=random.randint(0, 30))
        }
        projects.append(proj)
    return pd.DataFrame(projects)

def generate_employees(num=50, projects_df=None):
    employees = []
    project_ids = projects_df['project_id'].tolist()
    
    for _ in range(num):
        assigned_projects = random.sample(project_ids, k=random.randint(1, min(3, len(project_ids))))
        
        emp = {
            'employee_id': f"EMP-{fake.unique.random_number(digits=6, fix_len=True)}",
            'name': fake.name(),
            'email': fake.email(),
            'position': fake.job(),
            'department': random.choice(['Engineering', 'Marketing', 'Finance', 'HR', 'Operations']),
            'skills': ', '.join(random.choices([
                'Python', 'JavaScript', 'Data Analysis', 'Project Management',
                'Machine Learning', 'Cloud Architecture', 'Financial Modeling'
            ], k=random.randint(3, 5))),
            'project_ids': ','.join(assigned_projects),
            'hire_date': fake.date_between(start_date='-5y', end_date='today'),
            'last_updated': datetime.now() - timedelta(days=random.randint(0, 60))
        }
        employees.append(emp)
    return pd.DataFrame(employees)

def generate_text_profiles(employees_df):
    profiles = []
    for _, row in employees_df.iterrows():
        profile = f"""
        EMPLOYEE PROFILE: {row['name']} (ID: {row['employee_id']})
        Position: {row['position']} in {row['department']} department
        Background: {fake.paragraph(nb_sentences=3)}
        Key Skills: {row['skills']}
        Current Projects: {row['project_ids']}
        Performance Notes: {fake.paragraph(nb_sentences=2)}
        Last Updated: {datetime.now() - timedelta(days=random.randint(0, 30))}
        """
        profiles.append(profile)
    return "\n\n".join(profiles)

def generate_pdf_report(projects_df, filename):
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter
    
    report_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.drawString(100, height-50, f"Report Generated: {report_date}")
    
    y = height-100
    for _, proj in projects_df.iterrows():
        c.drawString(100, y, f"Project {proj['project_id']}: {proj['name']}")
        c.drawString(100, y-20, f"Status: {proj['status']} | Cost: ${proj['cost']:,} | Profit: ${proj['profit']:,}")
        y -= 50
        
        # Add a simple bar chart
        fig, ax = plt.subplots(figsize=(4, 2))
        ax.bar(['Cost', 'Profit'], [proj['cost']/10000, proj['profit']/10000])
        ax.set_ylabel('Amount ($10k)')
        chart_img = f"temp_chart_{proj['project_id']}.png"
        plt.savefig(chart_img, bbox_inches='tight')
        plt.close()
        
        c.drawImage(chart_img, 100, y-120, width=200, height=100)
        y -= 150
        
    c.save()
    # Clean up temp files
    for _, proj in projects_df.iterrows():
        os.remove(f"temp_chart_{proj['project_id']}.png")

# Generate all files
projects_df = generate_projects(10)
employees_df = generate_employees(50, projects_df)

employees_df.to_excel("employees.xlsx", index=False)
projects_df.to_excel("projects.xlsx", index=False)

with open("employee_profiles.txt", "w") as f:
    f.write(generate_text_profiles(employees_df))

generate_pdf_report(projects_df, "project_reports.pdf")