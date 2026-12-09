
import uuid

import pandas as pd

from src.processing.skills import extract_skills, skill_category


class Job:

    def __init__(self, title, company=None, city=None, role=None, level=None,
                 salary_min=None, salary_max=None, description=None, url=None, skills=None):
        self.title = title
        self.company = company
        self.city = city
        self.role = role
        self.level = level
        self.salary_min = salary_min
        self.salary_max = salary_max
        self.description = description
        self.url = url
        if skills is None:
            skills = []
        self.skills = skills

    def validate(self):
        errors = []
        if self.title is None or self.title.strip() == "":
            errors.append("Tiêu đề không được để trống.")
        if self.salary_min is not None and self.salary_min < 0:
            errors.append("Lương tối thiểu không được âm.")
        if self.salary_max is not None and self.salary_max < 0:
            errors.append("Lương tối đa không được âm.")
        if self.salary_min is not None and self.salary_max is not None:
            if self.salary_min > self.salary_max:
                errors.append("Lương tối thiểu lớn hơn lương tối đa.")
        return errors


class JobRepository:

    def __init__(self, conn):
        self.conn = conn


    def get_or_create_company(self, name):
        if name is None or str(name).strip() == "":
            return None
        name = str(name).strip()
        row = self.conn.execute("SELECT id FROM companies WHERE name = ?", (name,)).fetchone()
        if row is not None:
            return row["id"]
        cursor = self.conn.execute("INSERT INTO companies (name) VALUES (?)", (name,))
        return cursor.lastrowid

    def get_or_create_skill(self, name, category=None):
        row = self.conn.execute("SELECT id FROM skills WHERE name = ?", (name,)).fetchone()
        if row is not None:
            return row["id"]
        if category is None:
            category = skill_category(name)
        if category is None:
            category = "Khác"
        cursor = self.conn.execute("INSERT INTO skills (name, category) VALUES (?, ?)", (name, category))
        return cursor.lastrowid

    def set_job_skills(self, job_id, skills):
        self.conn.execute("DELETE FROM job_skills WHERE job_id = ?", (job_id,))
        for skill_name in skills:
            skill_id = self.get_or_create_skill(skill_name)
            self.conn.execute("INSERT OR IGNORE INTO job_skills (job_id, skill_id) VALUES (?, ?)",
                              (job_id, skill_id))

    def list_skills(self):
        sql = """
            SELECT s.id, s.name, s.category, COUNT(js.job_id) AS so_tin
            FROM skills s
            LEFT JOIN job_skills js ON js.skill_id = s.id
            GROUP BY s.id
            ORDER BY so_tin DESC, s.name
        """
        return pd.read_sql_query(sql, self.conn)

    def add_skill(self, name, category):
        skill_id = self.get_or_create_skill(name.strip(), category)
        self.conn.commit()
        return skill_id

    def delete_skill(self, skill_id):
        self.conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
        self.conn.commit()


    def add(self, job, source="manual"):
        errors = job.validate()
        if len(errors) > 0:
            raise ValueError("; ".join(errors))

        company_id = self.get_or_create_company(job.company)
        external_id = source + ":" + uuid.uuid4().hex[:12]    
        sql = """
            INSERT INTO jobs (external_id, title, company_id, city, role, level,
                              salary_min, salary_max, description, url, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor = self.conn.execute(sql, (external_id, job.title, company_id, job.city, job.role, job.level,
                                         job.salary_min, job.salary_max, job.description, job.url, source))
        job_id = cursor.lastrowid

        skills = job.skills
        if len(skills) == 0:
            skills = extract_skills(job.title + " " + (job.description or ""))
        self.set_job_skills(job_id, skills)

        self.conn.commit()
        return job_id

    def get(self, job_id):
        sql = """
            SELECT j.*, c.name AS company
            FROM jobs j
            LEFT JOIN companies c ON c.id = j.company_id
            WHERE j.id = ?
        """
        row = self.conn.execute(sql, (job_id,)).fetchone()
        if row is None:
            return None

        job = dict(row)
        sql_skills = """
            SELECT s.name FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            WHERE js.job_id = ?
            ORDER BY s.name
        """
        job["skills"] = []
        for skill_row in self.conn.execute(sql_skills, (job_id,)):
            job["skills"].append(skill_row["name"])
        return job

    def update(self, job_id, job):
        errors = job.validate()
        if len(errors) > 0:
            raise ValueError("; ".join(errors))

        company_id = self.get_or_create_company(job.company)
        sql = """
            UPDATE jobs
            SET title = ?, company_id = ?, city = ?, role = ?, level = ?,
                salary_min = ?, salary_max = ?, description = ?, url = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
        """
        self.conn.execute(sql, (job.title, company_id, job.city, job.role, job.level,
                                job.salary_min, job.salary_max, job.description, job.url, job_id))
        self.set_job_skills(job_id, job.skills)
        self.conn.commit()

    def delete(self, job_id):
        self.conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        self.conn.commit()


    def search(self, keyword="", cities=(), roles=(), levels=(), skills=(),
               min_salary=None, only_with_salary=False, sources=(), limit=5000):
        sql = """
            SELECT j.id, j.title, c.name AS company, j.city, j.role, j.level,
                   j.salary_min, j.salary_max, j.source, j.posted_date, j.url,
                   (SELECT GROUP_CONCAT(s.name, ', ')
                    FROM job_skills js JOIN skills s ON s.id = js.skill_id
                    WHERE js.job_id = j.id) AS skills
            FROM jobs j
            LEFT JOIN companies c ON c.id = j.company_id
            WHERE 1 = 1
        """
        params = []

        if keyword:
            sql += " AND (j.title LIKE ? OR c.name LIKE ? OR j.description LIKE ?)"
            params.append("%" + keyword + "%")
            params.append("%" + keyword + "%")
            params.append("%" + keyword + "%")

        
        filters = [("j.city", cities), ("j.role", roles), ("j.level", levels), ("j.source", sources)]
        for column, values in filters:
            if len(values) > 0:
                question_marks = ", ".join(["?"] * len(values))     
                sql += f" AND {column} IN ({question_marks})"
                params.extend(values)

        
        for skill_name in skills:
            sql += """ AND EXISTS (SELECT 1 FROM job_skills js JOIN skills s ON s.id = js.skill_id
                                   WHERE js.job_id = j.id AND s.name = ?)"""
            params.append(skill_name)

        if only_with_salary:
            sql += " AND (j.salary_min IS NOT NULL OR j.salary_max IS NOT NULL)"
        if min_salary:
            
            sql += " AND COALESCE(j.salary_max, j.salary_min) >= ?"
            params.append(min_salary)

        sql += " ORDER BY j.id DESC LIMIT ?"
        params.append(limit)
        return pd.read_sql_query(sql, self.conn, params=params)


    def upsert_many(self, df, run_id=None):
        n_new = 0
        n_duplicate = 0
        sql = """
            INSERT INTO jobs (external_id, title, company_id, city, location_raw, role, level,
                              salary_min, salary_max, salary_raw, description, url, posted_date, source, run_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        for row in df.to_dict("records"):
            found = self.conn.execute("SELECT id FROM jobs WHERE external_id = ?", (row["external_id"],)).fetchone()
            if found is not None:
                n_duplicate += 1
                continue

            company_id = self.get_or_create_company(row.get("company"))
            cursor = self.conn.execute(sql, (
                row["external_id"], row["title"], company_id, row.get("city"), row.get("location_raw"),
                row.get("role"), row.get("level"), row.get("salary_min"), row.get("salary_max"),
                row.get("salary_raw"), row.get("description"), row.get("url"), row.get("posted_date"),
                row["source"], run_id,
            ))
            self.set_job_skills(cursor.lastrowid, row.get("skills") or [])
            n_new += 1

        self.conn.commit()
        return n_new, n_duplicate


    def start_run(self, source, note=""):
        cursor = self.conn.execute("INSERT INTO etl_runs (source, note) VALUES (?, ?)", (source, note))
        self.conn.commit()
        return cursor.lastrowid

    def finish_run(self, run_id, n_fetched=0, n_kept=0, n_new=0, n_duplicate=0, status="ok"):
        sql = """
            UPDATE etl_runs
            SET n_fetched = ?, n_kept = ?, n_new = ?, n_duplicate = ?, status = ?
            WHERE id = ?
        """
        self.conn.execute(sql, (n_fetched, n_kept, n_new, n_duplicate, status, run_id))
        self.conn.commit()

    def list_runs(self):
        return pd.read_sql_query("SELECT * FROM etl_runs ORDER BY id DESC", self.conn)


    def jobs_dataframe(self):
        sql = """
            SELECT j.id, j.title, c.name AS company, j.city, j.role, j.level,
                   j.salary_min, j.salary_max, j.source, j.posted_date, j.created_at
            FROM jobs j
            LEFT JOIN companies c ON c.id = j.company_id
        """
        return pd.read_sql_query(sql, self.conn)

    def job_skills_dataframe(self):
        sql = """
            SELECT js.job_id, s.name AS skill, s.category
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
        """
        return pd.read_sql_query(sql, self.conn)

    def counts(self):
        result = {}
        result["jobs"] = self.conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        result["companies"] = self.conn.execute(
            "SELECT COUNT(DISTINCT company_id) FROM jobs WHERE company_id IS NOT NULL").fetchone()[0]
        result["skills"] = self.conn.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
        result["sources"] = self.conn.execute("SELECT COUNT(DISTINCT source) FROM jobs").fetchone()[0]
        result["last_run"] = self.conn.execute("SELECT MAX(run_at) FROM etl_runs").fetchone()[0]
        return result
