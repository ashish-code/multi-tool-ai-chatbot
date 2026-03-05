import pandas as pd
import random
from faker import Faker
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import os

fake = Faker()

# Constants with intentional conflicts
CONFLICT_VALUES = {
    "pi": [3.14, 3.14159, 3.14159265359, 3.0],  # Different precision levels plus wrong value
    "gravity": [9.8, 9.81, 10.0, 9.80665],      # Different precision plus wrong value
    "e": [2.71, 2.71828, 2.71828182846, 3.0]    # Different precision plus wrong value
}

def generate_projects(num=10):
    """Generate project data with intentional errors in constants"""
    projects = []
    statuses = ['Planning', 'Active', 'Delayed', 'Completed']
    
    for i in range(1, num + 1):
        cost = random.randint(50000, 500000)
        profit = cost * random.uniform(0.1, 0.5)
        
        # Insert conflicting constants
        constants_used = random.sample(list(CONFLICT_VALUES.keys()), k=2)
        constants_section = "\n\nPHYSICAL CONSTANTS USED:\n"
        for const in constants_used:
            constants_section += f"{const}: {random.choice(CONFLICT_VALUES[const])}\n"
        
        proj = {
            'project_id': f"PROJ-{i:03d}",
            'name': fake.catch_phrase(),
            'purpose': fake.sentence() + constants_section,
            'status': random.choice(statuses),
            'team_size': random.randint(3, 8),
            'cost': cost,
            'profit': round(profit, 2),
            'start_date': fake.date_between(start_date='-2y', end_date='today'),
            'end_date': fake.date_between(start_date='today', end_date='+1y'),
            'last_updated': datetime.now() - timedelta(days=random.randint(0, 30))
        }
        projects.append(proj)
    return pd.DataFrame(projects)

def generate_employees(num=50, projects_df=None):
    """Generate employee data with some incorrect project assignments"""
    employees = []
    project_ids = projects_df['project_id'].tolist()
    
    for _ in range(num):
        # Intentionally create some conflicting project assignments
        if random.random() < 0.2:  # 20% chance of conflict
            assigned_projects = random.sample(project_ids, k=random.randint(1, min(4, len(project_ids))))
            # Add a non-existent project to create conflict
            assigned_projects.append(f"PROJ-{random.randint(100, 200):03d}")
        else:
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

def generate_text_profiles(employees_df, projects_df):
    """Generate text profiles with conflicting information"""
    profiles = []
    for _, row in employees_df.iterrows():
        # Intentionally create some conflicts
        if random.random() < 0.3:  # 30% chance of conflict
            wrong_projects = [f"PROJ-{random.randint(100, 200):03d}" for _ in range(1, 3)]
            projects_list = row['project_ids'].split(',') + wrong_projects
        else:
            projects_list = row['project_ids'].split(',')
        
        # Add conflicting constant values
        constants_section = "\n\nKNOWLEDGE BASE:\n"
        for const in random.sample(list(CONFLICT_VALUES.keys()), k=2):
            constants_section += f"{const}: {random.choice(CONFLICT_VALUES[const])}\n"
        
        profile = f"""
        EMPLOYEE PROFILE: {row['name']} (ID: {row['employee_id']})
        Position: {row['position']} in {row['department']} department
        Background: {fake.paragraph(nb_sentences=3)}
        Key Skills: {row['skills']}
        Current Projects: {', '.join(projects_list)}
        Performance Notes: {fake.paragraph(nb_sentences=2)}
        {constants_section}
        Last Updated: {datetime.now() - timedelta(days=random.randint(0, 30))}
        """
        profiles.append(profile)
    return "\n\n".join(profiles)

def generate_pdf_report(projects_df, filename):
    """Generate PDF reports with conflicting data"""
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter
    
    report_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.drawString(100, height-50, f"Report Generated: {report_date}")
    
    y = height-100
    for _, proj in projects_df.iterrows():
        # Add conflicting financial data for some projects
        if random.random() < 0.4:  # 40% chance of conflict
            cost = proj['cost'] * random.uniform(0.9, 1.1)
            profit = proj['profit'] * random.uniform(0.8, 1.2)
            conflict_note = " (NOTE: Discrepancy with financial records)"
        else:
            cost = proj['cost']
            profit = proj['profit']
            conflict_note = ""
        
        c.drawString(100, y, f"Project {proj['project_id']}: {proj['name']}")
        c.drawString(100, y-20, f"Status: {proj['status']} | Cost: ${cost:,.2f} | Profit: ${profit:,.2f}{conflict_note}")
        y -= 50
        
        # Add a simple bar chart with possible conflicts
        fig, ax = plt.subplots(figsize=(4, 2))
        if random.random() < 0.3:  # 30% chance of chart conflict
            ax.bar(['Cost', 'Profit'], [cost/15000, profit/15000])  # Wrong scaling
            ax.set_ylabel('Amount ($15k)')
            conflict_label = " (WARNING: Inconsistent scaling)"
        else:
            ax.bar(['Cost', 'Profit'], [cost/10000, profit/10000])
            ax.set_ylabel('Amount ($10k)')
            conflict_label = ""
        
        chart_img = f"temp_chart_{proj['project_id']}.png"
        plt.savefig(chart_img, bbox_inches='tight')
        plt.close()
        
        c.drawString(100, y-20, f"Financial Overview{conflict_label}:")
        c.drawImage(chart_img, 100, y-120, width=200, height=100)
        y -= 150
        
        # Add conflicting constant values
        constants_used = random.sample(list(CONFLICT_VALUES.keys()), k=2)
        c.drawString(100, y-20, "Technical Constants:")
        y -= 30
        for const in constants_used:
            c.drawString(120, y-20, f"{const} = {random.choice(CONFLICT_VALUES[const])}")
            y -= 20
        
        y -= 50
        
    c.save()
    # Clean up temp files
    for _, proj in projects_df.iterrows():
        if os.path.exists(f"temp_chart_{proj['project_id']}.png"):
            os.remove(f"temp_chart_{proj['project_id']}.png")

def generate_web_content():
    """Generate mock web content with conflicts"""
    content = []
    for const, values in CONFLICT_VALUES.items():
        content.append(f"""
        {const.upper()}:
        - Wikipedia: {values[1]}
        - NASA: {values[2]}
        - High School Textbook: {values[0]}
        - Popular Science Blog: {values[3]}
        """)
    return "\n".join(content)

def save_web_content():
    """Save web content to a mock file"""
    with open("web_content.txt", "w") as f:
        f.write(generate_web_content())

# Generate all files
print("Generating conflict data...")
projects_df = generate_projects(10)
employees_df = generate_employees(50, projects_df)

print("Saving data files...")
employees_df.to_excel("employees.xlsx", index=False)
projects_df.to_excel("projects.xlsx", index=False)

with open("employee_profiles.txt", "w") as f:
    f.write(generate_text_profiles(employees_df, projects_df))

generate_pdf_report(projects_df, "project_reports.pdf")
save_web_content()

print("Data generation complete with intentional conflicts!")
print("Conflicts introduced in:")
print("- Project financial data")
print("- Employee project assignments")
print("- Physical constant values (pi, gravity, e)")
print("- Document scaling factors")
print("- Web data sources")