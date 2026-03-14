import mysql.connector


def get_connection():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",   # put your MySQL password if you set one
        database="resume_db",
        port=3306
    )
    return conn


# Save candidate result
def save_candidate(name, score, status):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO candidates (name, score, status)
    VALUES (%s, %s, %s)
    """

    cursor.execute(query, (name, score, status))
    conn.commit()

    cursor.close()
    conn.close()


# Get ranking data
def get_ranking():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
    SELECT name, score, status
    FROM candidates
    ORDER BY score DESC
    """

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return results