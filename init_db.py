import sqlite3

CAMINHO_BANCO = 'demandas.db'


def obter_colunas(cursor, tabela):
    cursor.execute(f'PRAGMA table_info({tabela})')
    return {row[1] for row in cursor.fetchall()}


def garantir_tabelas_auxiliares(cursor):
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            ativo BOOLEAN DEFAULT 1,
            data_criacao TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS prioridade (
            id INTEGER PRIMARY KEY,
            descricao TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS status_demanda (
            id INTEGER PRIMARY KEY,
            descricao TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS responsavel (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT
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


def migrar_demandas(cursor):
    colunas = obter_colunas(cursor, 'demandas')
    if 'data_prevista_resolucao' not in colunas:
        cursor.execute(
            'ALTER TABLE demandas ADD COLUMN data_prevista_resolucao TEXT'
        )
    if 'status_id' not in colunas:
        cursor.execute('ALTER TABLE demandas ADD COLUMN status_id INTEGER')
    if 'responsavel_id' not in colunas:
        cursor.execute('ALTER TABLE demandas ADD COLUMN responsavel_id INTEGER')
    if 'data_conclusao' not in colunas:
        cursor.execute('ALTER TABLE demandas ADD COLUMN data_conclusao TEXT')


def limpar_responsavel_inexistente(cursor):
    """Demandas apontando para responsável removido passam a sem responsável."""
    cursor.execute(
        '''
        UPDATE demandas SET responsavel_id = NULL
        WHERE responsavel_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM responsavel r WHERE r.id = demandas.responsavel_id)
        '''
    )


def remover_prioridade_critica_obsoleta(cursor):
    """Antiga prioridade 'Crítico' (id 4): migra para Alto (3) e remove o registro."""
    colunas_prioridade = obter_colunas(cursor, 'prioridade')
    if not colunas_prioridade:
        return
    cursor.execute(
        'UPDATE demandas SET prioridade_id = 3 WHERE prioridade_id = 4'
    )
    cursor.execute('DELETE FROM prioridade WHERE id = 4')


def popular_referencias(cursor):
    # Criar usuário admin padrão se não existir
    from datetime import datetime
    cursor.execute('SELECT COUNT(*) FROM usuarios WHERE usuario = ?', ('admin',))
    if cursor.fetchone()[0] == 0:
        data_criacao = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute(
            'INSERT INTO usuarios (usuario, senha, ativo, data_criacao) VALUES (?, ?, ?, ?)',
            ('admin', 'admin123', 1, data_criacao),
        )

    for pid, desc in (
        (1, 'Baixo'),
        (2, 'Medio'),
        (3, 'Alto'),
    ):
        cursor.execute(
            'INSERT OR IGNORE INTO prioridade (id, descricao) VALUES (?, ?)',
            (pid, desc),
        )

    for sid, desc in (
        (1, 'Aberta'),
        (2, 'Em andamento'),
        (3, 'Concluída'),
    ):
        cursor.execute(
            'INSERT OR IGNORE INTO status_demanda (id, descricao) VALUES (?, ?)',
            (sid, desc),
        )

    cursor.execute('SELECT COUNT(*) FROM solicitante')
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            '''INSERT INTO solicitante (id, nome, email, funcao, setor)
               VALUES (?, ?, ?, ?, ?)''',
            [
                (1, 'pedro', 'teste@gmail.com', 'Desenvolvedor', 'Tech Team'),
                (2, 'bernardo', 'bernardo@gmail.com', 'Analista de TI', 'Suporte'),
                (
                    3,
                    'gabriel',
                    'gabriel@gmail.com',
                    'Analista Financeiro',
                    'Financeiro',
                ),
            ],
        )

    cursor.execute('SELECT COUNT(*) FROM responsavel')
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            'INSERT INTO responsavel (nome, email) VALUES (?, ?)',
            [
                ('Ana Costa', 'ana@empresa.com'),
                ('Bruno Silva', 'bruno@empresa.com'),
            ],
        )

    cursor.execute('SELECT COUNT(*) FROM demandas')
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            '''INSERT INTO demandas (
                id, titulo, descricao, data_criacao, prioridade_id, solicitante_id,
                data_prevista_resolucao, status_id, responsavel_id, data_conclusao
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            [
                (
                    1,
                    'Corrigir bug no login',
                    'Usuários não conseguem fazer login',
                    '2024-01-15 10:30:00',
                    1,
                    1,
                    '2024-01-20 18:00:00',
                    3,
                    1,
                    '2024-01-19 14:00:00',
                ),
                (
                    2,
                    'Implementar relatório de vendas',
                    'Precisamos de um relatório mensal',
                    '2024-01-16 14:20:00',
                    2,
                    2,
                    '2024-02-01 12:00:00',
                    2,
                    1,
                    None,
                ),
                (
                    3,
                    'Melhorar performance',
                    'Sistema está lento',
                    '2024-01-17 09:15:00',
                    3,
                    2,
                    '2024-01-18 09:00:00',
                    1,
                    2,
                    None,
                ),
                (
                    4,
                    'Adicionar filtros',
                    'Usuários querem filtrar demandas',
                    '2024-01-18 11:00:00',
                    3,
                    3,
                    '2024-01-25 17:00:00',
                    1,
                    2,
                    None,
                ),
            ],
        )

    cursor.execute('SELECT COUNT(*) FROM comentarios')
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            '''INSERT INTO comentarios (id, demanda_id, comentario, data, solicitante_id)
               VALUES (?, ?, ?, ?, ?)''',
            [
                (1, 1, 'Vou investigar esse bug', '2024-01-15 11:00:00', 1),
                (2, 1, 'Bug corrigido na branch develop', '2024-01-15 16:30:00', 2),
                (3, 99, 'Este comentário está órfão', '2024-01-16 10:00:00', 3),
            ],
        )


def inicializar():
    conn = sqlite3.connect(CAMINHO_BANCO)
    cursor = conn.cursor()
    cursor.execute('PRAGMA foreign_keys = ON')

    garantir_tabelas_auxiliares(cursor)
    migrar_demandas(cursor)
    limpar_responsavel_inexistente(cursor)
    remover_prioridade_critica_obsoleta(cursor)
    popular_referencias(cursor)

    conn.commit()
    conn.close()
    print('Banco de dados criado ou atualizado com sucesso!')


if __name__ == '__main__':
    inicializar()
