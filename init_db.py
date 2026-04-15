import sqlite3


conn = sqlite3.connect('demandas.db')
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS prioridade (
    id INTEGER,
    descricao TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS solicitante (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT UNIQUE,
    funcao TEXT,
    setor TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS demandas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT,
    descricao TEXT,
    data_criacao TEXT,
    prioridade_id INTEGER,
    solicitante_id INTEGER,
    FOREIGN KEY (prioridade_id) REFERENCES prioridade(id),
    FOREIGN KEY (solicitante_id) REFERENCES solicitante(id)
)
''')


cursor.execute('''
CREATE TABLE IF NOT EXISTS comentarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    demanda_id INTEGER NOT NULL,
    comentario TEXT,
    data TEXT,
    solicitante_id INTEGER,
    FOREIGN KEY (solicitante_id) REFERENCES solicitante(id)
)
''')

cursor.execute("INSERT INTO prioridade VALUES (1, 'Baixo')")
cursor.execute("INSERT INTO prioridade VALUES (2, 'Medio')")
cursor.execute("INSERT INTO prioridade VALUES (3, 'Alto')")

cursor.execute("INSERT INTO solicitante VALUES (1, 'pedro', 'teste@gmail.com', 'Desenvolvedor', 'Tech Team')")
cursor.execute("INSERT INTO solicitante VALUES (2, 'bernardo', 'bernardo@gmail.com','Analista de TI', 'Suporte')")
cursor.execute("INSERT INTO solicitante VALUES (3, 'gabriel', 'gabriel@gmail.com', 'Analista Financeiro', 'Financeiro')")

cursor.execute("INSERT INTO demandas VALUES (1, 'Corrigir bug no login', 'Usuários não conseguem fazer login', '2024-01-15 10:30:00', 1, 1)")
cursor.execute("INSERT INTO demandas VALUES (2, 'Implementar relatório de vendas', 'Precisamos de um relatório mensal', '2024-01-16 14:20:00', 1, 2)")
cursor.execute("INSERT INTO demandas VALUES (3, 'Melhorar performance', 'Sistema está lento', '2024-01-17 09:15:00', 1, 2)")
cursor.execute("INSERT INTO demandas VALUES (4, 'Adicionar filtros', 'Usuários querem filtrar demandas', '2024-01-18 11:00:00', 2, 3)")

cursor.execute("INSERT INTO comentarios VALUES (1, 1, 'Vou investigar esse bug', '2024-01-15 11:00:00', 1)")
cursor.execute("INSERT INTO comentarios VALUES (2, 1, 'Bug corrigido na branch develop', '2024-01-15 16:30:00', 2)")
cursor.execute("INSERT INTO comentarios VALUES (3, 99, 'Este comentário está órfão', '2024-01-16 10:00:00', 3)")

conn.commit()
conn.close()

print("Banco de dados criado com sucesso!")
