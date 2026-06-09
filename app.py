from datetime import datetime
import logging
import os

import sqlite3
from io import BytesIO
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for, send_file
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

app = Flask(__name__)
app.secret_key = '123456'

LOG_FILE = os.path.join(os.path.dirname(__file__), 'demandas.log')
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s', '%Y-%m-%d %H:%M:%S'))
    logger.addHandler(handler)


def esta_logado():
    return session.get('usuario') is not None


def login_required(f):
    from functools import wraps

    @wraps(f)
    def decorador(*args, **kwargs):
        if not esta_logado():
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)

    return decorador


@app.route('/login', methods=['GET', 'POST'])
def login():
    if esta_logado():
        return redirect(url_for('index'))

    erro = None
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        senha = request.form.get('senha')

        if validar_credenciais_api(usuario, senha):
            session['usuario'] = usuario
            proxima = request.args.get('next') or url_for('index')
            return redirect(proxima)
        erro = 'Usuário ou senha inválidos.'

    return render_template('login.html', erro=erro)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


ID_STATUS_DEMANDA_CONCLUIDA = 3
ID_PRIORIDADE_ALTA = 3

STATUS_NAO_CONCLUIDA_D = (
    f'(d.status_id IS NULL OR d.status_id != {ID_STATUS_DEMANDA_CONCLUIDA})'
)

DATA_PREVISTA_VALIDA_D = (
    '(d.data_prevista_resolucao IS NOT NULL '
    'AND length(trim(d.data_prevista_resolucao)) > 0 '
    'AND date(d.data_prevista_resolucao) IS NOT NULL)'
)

DATAS_RESOLUCAO_VALIDAS_D = (
    '(d.data_criacao IS NOT NULL AND length(trim(d.data_criacao)) > 0 '
    'AND datetime(d.data_criacao) IS NOT NULL '
    'AND d.data_conclusao IS NOT NULL AND length(trim(d.data_conclusao)) > 0 '
    'AND datetime(d.data_conclusao) IS NOT NULL '
    'AND julianday(d.data_criacao) IS NOT NULL AND julianday(d.data_conclusao) IS NOT NULL '
    'AND (julianday(d.data_conclusao) - julianday(d.data_criacao)) >= 0)'
)

SQL_LISTAGEM_DEMANDA = f'''
    SELECT d.id, d.titulo, d.descricao, d.data_criacao, d.prioridade_id, d.solicitante_id,
           d.data_prevista_resolucao, d.status_id, d.responsavel_id, d.data_conclusao,
           p.descricao AS prioridade_descricao, s.nome AS solicitante_nome,
           COALESCE(st.descricao, 'Indefinido') AS status_descricao,
           CASE WHEN d.responsavel_id IS NULL THEN NULL
                ELSE COALESCE(r.nome, 'Sem responsável') END AS responsavel_nome,
           CASE WHEN {STATUS_NAO_CONCLUIDA_D}
                     AND d.prioridade_id = {ID_PRIORIDADE_ALTA}
                     AND {DATA_PREVISTA_VALIDA_D}
                     AND date(d.data_prevista_resolucao) < date('now')
                THEN 1 ELSE 0 END AS eh_critica
    FROM demandas d
    LEFT JOIN prioridade p ON d.prioridade_id = p.id
    LEFT JOIN solicitante s ON d.solicitante_id = s.id
    LEFT JOIN status_demanda st ON d.status_id = st.id
    LEFT JOIN responsavel r ON d.responsavel_id = r.id
'''

PESO_DEMANDA_SQL = f"""CASE
  WHEN d.prioridade_id = {ID_PRIORIDADE_ALTA} AND {DATA_PREVISTA_VALIDA_D}
       AND {STATUS_NAO_CONCLUIDA_D}
       AND date(d.data_prevista_resolucao) < date('now') THEN 2
  WHEN d.prioridade_id = {ID_PRIORIDADE_ALTA} AND {DATA_PREVISTA_VALIDA_D}
       AND d.status_id = {ID_STATUS_DEMANDA_CONCLUIDA}
       AND datetime(d.data_conclusao) IS NOT NULL
       AND datetime(d.data_prevista_resolucao) IS NOT NULL
       AND datetime(d.data_conclusao) > datetime(d.data_prevista_resolucao) THEN 2
  ELSE 1
END"""

CONDICAO_ATRASADA_SQL = f"""(
    {STATUS_NAO_CONCLUIDA_D}
    AND {DATA_PREVISTA_VALIDA_D}
    AND date(d.data_prevista_resolucao) < date('now')
)"""


def parse_data_iso_segura(valor):
    if not valor or not str(valor).strip():
        return None
    texto = str(valor).strip()[:10]
    try:
        datetime.strptime(texto, '%Y-%m-%d')
        return texto
    except ValueError:
        return None


def montar_where_filtros_graficos(args):
    """Monta cláusula AND (sem WHERE) e parâmetros a partir dos filtros da requisição."""
    partes = []
    params = []
    di = parse_data_iso_segura(args.get('data_inicio'))
    df = parse_data_iso_segura(args.get('data_fim'))
    if di:
        partes.append('date(d.data_criacao) >= date(?)')
        params.append(di)
    if df:
        partes.append('date(d.data_criacao) <= date(?)')
        params.append(df)
    resp = (args.get('responsavel_id') or '').strip()
    if resp == '__sem__':
        partes.append('d.responsavel_id IS NULL')
    elif resp:
        try:
            partes.append('d.responsavel_id = ?')
            params.append(int(resp))
        except ValueError:
            pass
    pri = (args.get('prioridade_id') or '').strip()
    if pri:
        try:
            partes.append('d.prioridade_id = ?')
            params.append(int(pri))
        except ValueError:
            pass
    st = (args.get('status_id') or '').strip()
    if st == '__indefinido__':
        partes.append('d.status_id IS NULL')
    elif st:
        try:
            partes.append('d.status_id = ?')
            params.append(int(st))
        except ValueError:
            pass
    if not partes:
        return '1=1', []
    return ' AND '.join(partes), params


def linhas_para_json(linhas):
    return [dict(row) for row in linhas]


def consultar_dados_graficos(cursor, args):
    where_sql, params_base = montar_where_filtros_graficos(args)

    por_status = cursor.execute(
        f'''
        SELECT COALESCE(st.id, -1) AS status_id,
               COALESCE(st.descricao, 'Indefinido') AS nome,
               COUNT(*) AS total,
               SUM(CASE WHEN {CONDICAO_ATRASADA_SQL} THEN 1 ELSE 0 END) AS atrasadas
        FROM demandas d
        LEFT JOIN status_demanda st ON d.status_id = st.id
        WHERE {where_sql}
        GROUP BY COALESCE(st.id, -1), COALESCE(st.descricao, 'Indefinido')
        ORDER BY status_id
        ''',
        params_base,
    ).fetchall()

    por_prioridade = cursor.execute(
        f'''
        SELECT p.id AS prioridade_id, p.descricao AS nome,
               COUNT(*) AS total,
               SUM(CASE WHEN {CONDICAO_ATRASADA_SQL} THEN 1 ELSE 0 END) AS atrasadas
        FROM demandas d
        JOIN prioridade p ON d.prioridade_id = p.id
        WHERE {where_sql}
        GROUP BY p.id, p.descricao
        ORDER BY p.id
        ''',
        params_base,
    ).fetchall()

    evolucao = cursor.execute(
        f'''
        SELECT strftime('%Y-%m', d.data_criacao) AS periodo,
               COUNT(*) AS quantidade,
               SUM({PESO_DEMANDA_SQL}) AS quantidade_ponderada
        FROM demandas d
        WHERE {where_sql}
          AND d.data_criacao IS NOT NULL
          AND length(trim(d.data_criacao)) > 0
          AND datetime(d.data_criacao) IS NOT NULL
        GROUP BY strftime('%Y-%m', d.data_criacao)
        HAVING periodo IS NOT NULL AND length(periodo) = 7
        ORDER BY periodo
        ''',
        params_base,
    ).fetchall()

    linha_media = cursor.execute(
        f'''
        SELECT
            SUM((julianday(d.data_conclusao) - julianday(d.data_criacao)) * 24.0 * ({PESO_DEMANDA_SQL}))
            / NULLIF(SUM({PESO_DEMANDA_SQL}), 0) AS horas_ponderadas,
            AVG((julianday(d.data_conclusao) - julianday(d.data_criacao)) * 24.0) AS horas_simples
        FROM demandas d
        WHERE d.status_id = ?
          AND ({DATAS_RESOLUCAO_VALIDAS_D})
          AND ({where_sql})
        ''',
        (ID_STATUS_DEMANDA_CONCLUIDA, *params_base),
    ).fetchone()

    return {
        'por_status': linhas_para_json(por_status),
        'por_prioridade': linhas_para_json(por_prioridade),
        'evolucao': linhas_para_json(evolucao),
        'media_resolucao_horas_ponderada': linha_media['horas_ponderadas'],
        'media_resolucao_horas_simples': linha_media['horas_simples'],
    }


@app.template_filter('formatar_data')
def formatar_data(value):
    if not value:
        return '—'
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%dT%H:%M', '%Y-%m-%d'):
        try:
            dt = datetime.strptime(str(value).replace('T', ' '), fmt)
            return dt.strftime('%d/%m/%Y %H:%M')
        except ValueError:
            continue
    return str(value)


@app.template_filter('para_entrada_data_hora')
def para_entrada_data_hora(value):
    if not value:
        return ''
    texto = str(value).replace('T', ' ')
    if len(texto) >= 16:
        return f'{texto[0:10]}T{texto[11:16]}'
    if len(texto) >= 10:
        return texto[0:10]
    return texto


def obter_conexao():
    """
    Obtém conexão com banco de dados.
    Garante que demandas apontando para responsáveis deletados sejam limpas.
    """
    conn = sqlite3.connect('demandas.db')
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    try:
        cur = conn.cursor()
        # Limpar demandas que apontam para responsáveis inexistentes
        cur.execute(
            '''
            UPDATE demandas SET responsavel_id = NULL
            WHERE responsavel_id IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM responsavel r WHERE r.id = demandas.responsavel_id)
            '''
        )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
    return conn


def normalizar_data_prevista(valor):
    """
    Normaliza e valida data prevista.
    Retorna None se data for inválida ou vazia.
    """
    if not valor or not str(valor).strip():
        return None
    texto = str(valor).strip().replace('T', ' ')
    if len(texto) == 10:
        candidato = f'{texto} 23:59:59'
    elif len(texto) == 16:
        candidato = f'{texto}:00'
    else:
        candidato = texto
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            datetime.strptime(candidato[:19] if len(candidato) >= 19 else candidato, fmt)
            return candidato if len(candidato) >= 19 else candidato
        except ValueError:
            continue
    return None


def parse_id_status_formulario(valor_bruto):
    """
    Converte valor de status do formulário.
    Retorna None se vazio (permitindo demandas sem status definido).
    Retorna int se válido.
    """
    if valor_bruto is None or str(valor_bruto).strip() == '':
        return None
    try:
        return int(str(valor_bruto).strip())
    except (ValueError, TypeError):
        return None


@app.route('/')
def index():
    if not esta_logado():
        return render_template('login.html', erro=None)

    prioridade_filtro = request.args.get('prioridade')
    solicitante_filtro = request.args.get('solicitante')

    conn = obter_conexao()
    cursor = conn.cursor()
    prioridades = cursor.execute('SELECT * FROM prioridade ORDER BY id').fetchall()
    solicitantes = cursor.execute(
        'SELECT * FROM solicitante ORDER BY nome'
    ).fetchall()

    query = f'{SQL_LISTAGEM_DEMANDA} WHERE 1=1'
    params = []

    if prioridade_filtro:
        query += ' AND d.prioridade_id = ?'
        params.append(prioridade_filtro)

    if solicitante_filtro:
        query += ' AND d.solicitante_id = ?'
        params.append(solicitante_filtro)

    query += ' ORDER BY d.data_criacao DESC'
    demandas = cursor.execute(query, params).fetchall()
    conn.close()

    return render_template(
        'index.html',
        demandas=demandas,
        prioridades=prioridades,
        solicitantes=solicitantes,
        filtro_ativo=prioridade_filtro,
        solicitante_filtro_ativo=solicitante_filtro,
        termo_busca=None,
    )


@app.route('/painel_gerencial')
@login_required
def painel_gerencial():
    conn = obter_conexao()
    c = conn.cursor()

    total = c.execute('SELECT COUNT(*) FROM demandas').fetchone()[0]
    abertas = c.execute(
        'SELECT COUNT(*) FROM demandas WHERE status_id IS NULL OR status_id IN (1, 2)'
    ).fetchone()[0]
    concluidas = c.execute(
        'SELECT COUNT(*) FROM demandas WHERE status_id = ?', (ID_STATUS_DEMANDA_CONCLUIDA,)
    ).fetchone()[0]
    atrasadas = c.execute(
        f'''
        SELECT COUNT(*) FROM demandas d
        WHERE {STATUS_NAO_CONCLUIDA_D}
          AND {DATA_PREVISTA_VALIDA_D}
          AND date(d.data_prevista_resolucao) < date('now')
        ''',
    ).fetchone()[0]

    criticas_alta_prazo_excedido = c.execute(
        f'''
        SELECT COUNT(*) FROM demandas d
        WHERE {STATUS_NAO_CONCLUIDA_D}
          AND d.prioridade_id = ?
          AND {DATA_PREVISTA_VALIDA_D}
          AND date(d.data_prevista_resolucao) < date('now')
        ''',
        (ID_PRIORIDADE_ALTA,),
    ).fetchone()[0]

    linha_tempo = c.execute(
        f'''
        SELECT SUM((julianday(d.data_conclusao) - julianday(d.data_criacao)) * 24.0 * ({PESO_DEMANDA_SQL}))
               / NULLIF(SUM({PESO_DEMANDA_SQL}), 0) AS horas
        FROM demandas d
        WHERE d.status_id = ?
          AND ({DATAS_RESOLUCAO_VALIDAS_D})
        ''',
        (ID_STATUS_DEMANDA_CONCLUIDA,),
    ).fetchone()
    horas_media = linha_tempo['horas'] if linha_tempo else None

    por_responsavel = c.execute(
        f'''
        SELECT r.id, r.nome,
               COUNT(d.id) AS total,
               SUM(CASE WHEN d.id IS NOT NULL AND (d.status_id IS NULL OR d.status_id != ?)
                    THEN 1 ELSE 0 END) AS abertas,
               SUM(CASE WHEN d.id IS NOT NULL AND d.status_id = ? THEN 1 ELSE 0 END) AS concluidas
        FROM responsavel r
        LEFT JOIN demandas d ON d.responsavel_id = r.id
        GROUP BY r.id, r.nome
        ORDER BY total DESC, r.nome
        ''',
        (ID_STATUS_DEMANDA_CONCLUIDA, ID_STATUS_DEMANDA_CONCLUIDA),
    ).fetchall()

    sem_responsavel = c.execute(
        f'''
        SELECT COUNT(*) FROM demandas d
        WHERE (d.responsavel_id IS NULL
               OR NOT EXISTS (SELECT 1 FROM responsavel r WHERE r.id = d.responsavel_id))
          AND (d.status_id IS NULL OR d.status_id != ?)
        ''',
        (ID_STATUS_DEMANDA_CONCLUIDA,),
    ).fetchone()[0]

    conn.close()

    return render_template(
        'painel_gerencial.html',
        kpi_total=total,
        kpi_abertas=abertas,
        kpi_concluidas=concluidas,
        kpi_atrasadas=atrasadas,
        kpi_criticas=criticas_alta_prazo_excedido,
        horas_media_resolucao=horas_media,
        por_responsavel=por_responsavel,
        sem_responsavel=sem_responsavel,
    )


@app.route('/nova_demanda', methods=['GET', 'POST'])
@login_required
def nova_demanda():
    if request.method == 'POST':
        titulo = request.form['titulo']
        descricao = request.form['descricao']
        solicitante_id = request.form['solicitante_id']
        prioridade_id = request.form['prioridade_id']
        status_id = parse_id_status_formulario(request.form.get('status_id'))
        responsavel_id = request.form.get('responsavel_id') or None
        if responsavel_id == '':
            responsavel_id = None
        data_prevista = normalizar_data_prevista(
            request.form.get('data_prevista_resolucao')
        )

        conn = obter_conexao()
        cursor = conn.cursor()
        data_criacao = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute(
            '''
            INSERT INTO demandas (
                titulo, descricao, data_criacao, prioridade_id, solicitante_id,
                data_prevista_resolucao, status_id, responsavel_id, data_conclusao
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)
            ''',
            (
                titulo,
                descricao,
                data_criacao,
                prioridade_id,
                solicitante_id,
                data_prevista,
                status_id,
                responsavel_id,
            ),
        )
        demanda_id = cursor.lastrowid
        conn.commit()
        logger.info(
            'DEMANDA CRIADA id=%s | titulo=%s | solicitante_id=%s | prioridade_id=%s | status_id=%s | responsavel_id=%s | data_prevista_resolucao=%s',
            demanda_id,
            titulo,
            solicitante_id,
            prioridade_id,
            status_id,
            responsavel_id,
            data_prevista,
        )
        conn.close()

        flash('Salvo!')
        return redirect('/')

    conn = obter_conexao()
    cursor = conn.cursor()
    solicitantes = cursor.execute('SELECT * FROM solicitante ORDER BY nome').fetchall()
    prioridades = cursor.execute('SELECT * FROM prioridade ORDER BY id').fetchall()
    status_lista = cursor.execute(
        'SELECT * FROM status_demanda ORDER BY id'
    ).fetchall()
    responsaveis = cursor.execute(
        'SELECT * FROM responsavel ORDER BY nome'
    ).fetchall()
    conn.close()
    return render_template(
        'nova_demanda.html',
        prioridades=prioridades,
        solicitantes=solicitantes,
        status_lista=status_lista,
        responsaveis=responsaveis,
    )


@app.route('/editar/<id>', methods=['GET', 'POST'])
@login_required
def editar(id):
    conn = obter_conexao()
    cursor = conn.cursor()

    if request.method == 'POST':
        titulo = request.form['titulo']
        descricao = request.form['descricao']
        solicitante_id = request.form['solicitante_id']
        prioridade_id = request.form['prioridade_id']
        status_id = parse_id_status_formulario(request.form.get('status_id'))
        responsavel_id = request.form.get('responsavel_id') or None
        if responsavel_id == '':
            responsavel_id = None
        data_prevista = normalizar_data_prevista(
            request.form.get('data_prevista_resolucao')
        )

        if status_id == ID_STATUS_DEMANDA_CONCLUIDA:
            existente = cursor.execute(
                'SELECT data_conclusao FROM demandas WHERE id = ?', (id,)
            ).fetchone()
            data_conclusao = (
                existente[0]
                if existente and existente[0]
                else datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )
        else:
            data_conclusao = None

        cursor.execute(
            '''
            UPDATE demandas SET titulo=?, descricao=?, solicitante_id=?,
            prioridade_id=?, data_prevista_resolucao=?, status_id=?,
            responsavel_id=?, data_conclusao=?
            WHERE id=?
            ''',
            (
                titulo,
                descricao,
                solicitante_id,
                prioridade_id,
                data_prevista,
                status_id,
                responsavel_id,
                data_conclusao,
                id,
            ),
        )
        conn.commit()
        logger.info(
            'DEMANDA ALTERADA id=%s | titulo=%s | solicitante_id=%s | prioridade_id=%s | status_id=%s | responsavel_id=%s | data_prevista_resolucao=%s',
            id,
            titulo,
            solicitante_id,
            prioridade_id,
            status_id,
            responsavel_id,
            data_prevista,
        )
        conn.close()
        return redirect('/')

    demanda = cursor.execute(
        f'{SQL_LISTAGEM_DEMANDA} WHERE d.id = ?', (id,)
    ).fetchone()
    prioridades = cursor.execute('SELECT * FROM prioridade ORDER BY id').fetchall()
    solicitantes = cursor.execute('SELECT * FROM solicitante ORDER BY nome').fetchall()
    status_lista = cursor.execute(
        'SELECT * FROM status_demanda ORDER BY id'
    ).fetchall()
    responsaveis = cursor.execute(
        'SELECT * FROM responsavel ORDER BY nome'
    ).fetchall()
    conn.close()
    return render_template(
        'editar.html',
        demanda=demanda,
        prioridades=prioridades,
        solicitantes=solicitantes,
        status_lista=status_lista,
        responsaveis=responsaveis,
    )


@app.route('/deletar/<id>')
@login_required
def deletar(id):
    conn = obter_conexao()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM demandas WHERE id=?', (id,))
    conn.commit()
    logger.info('DEMANDA DELETADA id=%s', id)
    conn.close()
    flash('Deletado!')
    return redirect('/')


@app.route('/buscar')
@login_required
def buscar():
    termo = request.args.get('q', '') or ''
    conn = obter_conexao()
    cursor = conn.cursor()
    solicitantes = cursor.execute(
        'SELECT * FROM solicitante ORDER BY nome'
    ).fetchall()
    prioridades = cursor.execute('SELECT * FROM prioridade ORDER BY id').fetchall()
    like = f'%{termo}%'
    resultados = cursor.execute(
        f'''
        {SQL_LISTAGEM_DEMANDA}
        WHERE d.titulo LIKE ? OR d.descricao LIKE ?
        ORDER BY d.data_criacao DESC
        ''',
        (like, like),
    ).fetchall()
    conn.close()
    return render_template(
        'index.html',
        demandas=resultados,
        prioridades=prioridades,
        solicitantes=solicitantes,
        filtro_ativo=None,
        solicitante_filtro_ativo=None,
        termo_busca=termo,
    )


@app.route('/detalhes/<id>')
@login_required
def detalhes(id):
    conn = obter_conexao()
    cursor = conn.cursor()
    demanda = cursor.execute(
        f'{SQL_LISTAGEM_DEMANDA} WHERE d.id = ?', (id,)
    ).fetchone()
    solicitantes = cursor.execute(
        'SELECT * FROM solicitante ORDER BY nome'
    ).fetchall()
    comentarios = cursor.execute(
        '''
        SELECT comentarios.*, s.nome
        FROM comentarios
        LEFT JOIN solicitante s ON s.id = comentarios.solicitante_id
        WHERE demanda_id = ?
        ORDER BY comentarios.data
        ''',
        (id,),
    ).fetchall()
    conn.close()

    return render_template(
        'detalhes.html',
        demanda=demanda,
        comentarios=comentarios,
        solicitantes=solicitantes,
    )


@app.route('/adicionar_comentario/<demanda_id>', methods=['POST'])
@login_required
def adicionar_comentario(demanda_id):
    comentario = request.form['comentario']
    solicitante_id = request.form['solicitante_id']
    agora = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    conn = obter_conexao()
    cursor = conn.cursor()
    cursor.execute(
        '''
        INSERT INTO comentarios (demanda_id, comentario, data, solicitante_id)
        VALUES (?, ?, ?, ?)
        ''',
        (demanda_id, comentario, agora, solicitante_id),
    )
    conn.commit()
    conn.close()

    return redirect(url_for('detalhes', id=demanda_id))


@app.route('/novo_solicitante', methods=['GET', 'POST'])
@login_required
def novo_solicitante():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        funcao = request.form['funcao']
        setor = request.form['setor']

        conn = obter_conexao()
        cursor = conn.cursor()

        try:
            cursor.execute(
                'INSERT INTO solicitante (nome, email, funcao, setor) VALUES (?, ?, ?, ?)',
                (nome, email, funcao, setor),
            )
            conn.commit()
            conn.close()
            flash('Solicitante cadastrado com sucesso!')
            return redirect('/')
        except sqlite3.IntegrityError:
            conn.close()
            flash('Email já cadastrado!')
            return redirect('/novo_solicitante')

    return render_template('novo_solicitante.html')


@app.route('/graficos_demandas')
@login_required
def graficos_demandas():
    conn = obter_conexao()
    cursor = conn.cursor()
    responsaveis = cursor.execute(
        'SELECT id, nome FROM responsavel ORDER BY nome'
    ).fetchall()
    prioridades = cursor.execute(
        'SELECT id, descricao FROM prioridade ORDER BY id'
    ).fetchall()
    status_lista = cursor.execute(
        'SELECT id, descricao FROM status_demanda ORDER BY id'
    ).fetchall()
    conn.close()
    return render_template(
        'graficos_demandas.html',
        responsaveis=responsaveis,
        prioridades=prioridades,
        status_lista=status_lista,
    )


@app.route('/api/graficos/dados')
@login_required
def api_graficos_dados():
    conn = obter_conexao()
    cursor = conn.cursor()
    try:
        dados = consultar_dados_graficos(cursor, request.args)
    finally:
        conn.close()
    return jsonify(dados)


def formatar_data_br(data_str):
    """Formata data para formato brasileiro."""
    if not data_str:
        return '—'
    try:
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
            try:
                dt = datetime.strptime(str(data_str).replace('T', ' ')[:19], fmt)
                return dt.strftime('%d/%m/%Y %H:%M')
            except ValueError:
                continue
        return str(data_str)
    except Exception:
        return str(data_str)


def calcular_dias_atraso(data_prevista):
    """Calcula dias de atraso a partir da data prevista."""
    if not data_prevista:
        return None
    try:
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
            try:
                dt_prevista = datetime.strptime(str(data_prevista).replace('T', ' ')[:19], fmt)
                dias = (datetime.now() - dt_prevista).days
                return max(0, dias)
            except ValueError:
                continue
        return None
    except Exception:
        return None


@app.route('/relatorio/demandas_criticas_pdf')
@login_required
def relatorio_demandas_criticas_pdf():
    """
    Gera relatório em PDF das demandas críticas.
    Demandas críticas: Prioridade Alta + Prazo Excedido + Status Aberto/Em Andamento
    """
    conn = obter_conexao()
    cursor = conn.cursor()

    # Buscar demandas críticas
    demandas_criticas = cursor.execute(
        f'''
        SELECT d.id, d.titulo, d.descricao, d.data_criacao, d.data_prevista_resolucao,
               d.status_id, p.descricao AS prioridade_descricao, s.nome AS solicitante_nome,
               r.nome AS responsavel_nome, st.descricao AS status_descricao
        FROM demandas d
        LEFT JOIN prioridade p ON d.prioridade_id = p.id
        LEFT JOIN solicitante s ON d.solicitante_id = s.id
        LEFT JOIN status_demanda st ON d.status_id = st.id
        LEFT JOIN responsavel r ON d.responsavel_id = r.id
        WHERE {STATUS_NAO_CONCLUIDA_D}
          AND d.prioridade_id = {ID_PRIORIDADE_ALTA}
          AND {DATA_PREVISTA_VALIDA_D}
          AND date(d.data_prevista_resolucao) < date('now')
        ORDER BY d.data_prevista_resolucao ASC
        '''
    ).fetchall()

    conn.close()

    # Criar PDF em memória
    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title='Relatório de Demandas Críticas'
    )

    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#ef4444'),
        spaceAfter=6,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#1f2937'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#374151')
    )

    # Conteúdo do PDF
    content = []

    # Título
    content.append(
        Paragraph(
            '⚠️ RELATÓRIO DE DEMANDAS CRÍTICAS',
            title_style
        )
    )
    content.append(
        Paragraph(
            f'Gerado em {datetime.now().strftime("%d/%m/%Y às %H:%M")}',
            styles['Normal']
        )
    )
    content.append(Spacer(1, 0.2 * inch))

    # Resumo
    total = len(demandas_criticas)
    content.append(
        Paragraph(
            f'<b>Total de Demandas Críticas:</b> {total}',
            heading_style
        )
    )
    content.append(Spacer(1, 0.15 * inch))

    if total == 0:
        content.append(
            Paragraph(
                '✅ Nenhuma demanda crítica encontrada!',
                ParagraphStyle(
                    'Success',
                    parent=styles['Normal'],
                    fontSize=12,
                    textColor=colors.HexColor('#16a34a'),
                    fontName='Helvetica-Bold'
                )
            )
        )
    else:
        # Tabela de demandas
        for idx, demanda in enumerate(demandas_criticas, 1):
            dias_atraso = calcular_dias_atraso(demanda['data_prevista_resolucao'])
            dias_txt = f'{dias_atraso} dias em atraso' if dias_atraso else '—'

            # Informações da demanda
            content.append(
                Paragraph(
                    f'<b>#{demanda["id"]} — {demanda["titulo"]}</b>',
                    heading_style
                )
            )

            # Tabela com detalhes
            dados_tabela = [
                ['Campo', 'Valor'],
                ['Data de Criação', formatar_data_br(demanda['data_criacao'])],
                ['Data Prevista', formatar_data_br(demanda['data_prevista_resolucao'])],
                ['Atraso', dias_txt],
                ['Solicitante', demanda['solicitante_nome'] or '—'],
                ['Responsável', demanda['responsavel_nome'] or 'Sem responsável'],
                ['Status', demanda['status_descricao'] or 'Indefinido'],
                ['Descrição', demanda['descricao'] or '—'],
            ]

            tabela = Table(
                dados_tabela,
                colWidths=[2 * inch, 4 * inch],
                style=TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ef4444')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')]),
                ])
            )
            content.append(tabela)
            content.append(Spacer(1, 0.25 * inch))

            # Page break a cada 3 demandas para melhor formatação
            if idx % 3 == 0 and idx < total:
                content.append(PageBreak())

    # Rodapé
    content.append(Spacer(1, 0.3 * inch))
    content.append(
        Paragraph(
            '<i>Relatório gerado automaticamente pelo Sistema de Gestão de Demandas</i>',
            ParagraphStyle(
                'Footer',
                parent=styles['Normal'],
                fontSize=8,
                textColor=colors.HexColor('#9ca3af'),
                alignment=TA_CENTER
            )
        )
    )

    # Gerar PDF
    doc.build(content)
    pdf_buffer.seek(0)

    # Retornar como download
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'demandas_criticas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    )


# ============================================================================
# AUTENTICAÇÃO E AUTORIZAÇÃO - API REST
# ============================================================================

def validar_credenciais_api(usuario, senha):

    if not usuario or not senha:
        return False
    
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    try:
        cursor.execute(
            'SELECT id FROM usuarios WHERE usuario = ? AND senha = ? AND ativo = 1',
            (usuario, senha),
        )
        resultado = cursor.fetchone()
        conn.close()
        return resultado is not None
    except Exception:
        conn.close()
        return False


def obter_credenciais_da_requisicao():
    # Tentar Basic Auth
    auth = request.authorization
    if auth and auth.username and auth.password:
        return auth.username, auth.password
    
    # Tentar JSON
    if request.is_json:
        data = request.get_json()
        if data and 'usuario' in data and 'senha' in data:
            return data.get('usuario'), data.get('senha')
    
    # Tentar form data
    usuario = request.form.get('usuario') or request.args.get('usuario')
    senha = request.form.get('senha') or request.args.get('senha')
    if usuario and senha:
        return usuario, senha
    
    return None, None


def requer_autenticacao(f):
    from functools import wraps
    
    @wraps(f)
    def decorador(*args, **kwargs):
        usuario, senha = obter_credenciais_da_requisicao()
        
        if not validar_credenciais_api(usuario, senha):
            return jsonify({
                'status': 'erro',
                'mensagem': 'Credenciais inválidas. Use usuario e senha válidos.',
                'codigo': 401
            }), 401
        
        return f(*args, **kwargs)
    
    return decorador


# ============================================================================
# ROTAS DE API REST - DOCUMENTADAS
# ============================================================================

@app.route('/api/v1/demandas', methods=['GET'])
@requer_autenticacao
def api_listar_demandas():
    try:
        prioridade_id = request.args.get('prioridade_id')
        status_id = request.args.get('status_id')
        solicitante_id = request.args.get('solicitante_id')
        limite = request.args.get('limite', 50, type=int)
        deslocamento = request.args.get('deslocamento', 0, type=int)
        
        conn = obter_conexao()
        cursor = conn.cursor()
        
        query = f'{SQL_LISTAGEM_DEMANDA} WHERE 1=1'
        params = []
        
        if prioridade_id:
            query += ' AND d.prioridade_id = ?'
            params.append(prioridade_id)
        
        if status_id:
            query += ' AND d.status_id = ?'
            params.append(status_id)
        
        if solicitante_id:
            query += ' AND d.solicitante_id = ?'
            params.append(solicitante_id)
        
        query += ' ORDER BY d.data_criacao DESC LIMIT ? OFFSET ?'
        params.extend([limite, deslocamento])
        
        demandas = cursor.execute(query, params).fetchall()
        total = cursor.execute(
            'SELECT COUNT(*) FROM demandas'
        ).fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'status': 'sucesso',
            'dados': [dict(row) for row in demandas],
            'total': total,
            'limite': limite,
            'deslocamento': deslocamento,
            'contador': len(demandas)
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e),
            'codigo': 500
        }), 500


@app.route('/api/v1/demandas/<int:demanda_id>', methods=['GET'])
@requer_autenticacao
def api_obter_demanda(demanda_id):
    try:
        conn = obter_conexao()
        cursor = conn.cursor()
        
        demanda = cursor.execute(
            f'{SQL_LISTAGEM_DEMANDA} WHERE d.id = ?', (demanda_id,)
        ).fetchone()
        
        if not demanda:
            conn.close()
            return jsonify({
                'status': 'erro',
                'mensagem': f'Demanda {demanda_id} não encontrada',
                'codigo': 404
            }), 404
        
        # Buscar comentários
        comentarios = cursor.execute(
            '''
            SELECT id, comentario, data, solicitante_id
            FROM comentarios
            WHERE demanda_id = ?
            ORDER BY data
            ''',
            (demanda_id,),
        ).fetchall()
        
        conn.close()
        
        return jsonify({
            'status': 'sucesso',
            'dados': dict(demanda),
            'comentarios': [dict(c) for c in comentarios]
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e),
            'codigo': 500
        }), 500


@app.route('/api/v1/demandas', methods=['POST'])
@requer_autenticacao
def api_criar_demanda():
    try:
        dados = request.get_json()
        
        if not dados or not dados.get('titulo'):
            return jsonify({
                'status': 'erro',
                'mensagem': 'Título é obrigatório',
                'codigo': 400
            }), 400
        
        titulo = dados.get('titulo')
        descricao = dados.get('descricao', '')
        solicitante_id = dados.get('solicitante_id')
        prioridade_id = dados.get('prioridade_id')
        status_id = dados.get('status_id')
        responsavel_id = dados.get('responsavel_id')
        data_prevista = normalizar_data_prevista(
            dados.get('data_prevista_resolucao')
        )
        
        conn = obter_conexao()
        cursor = conn.cursor()
        
        data_criacao = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute(
            '''
            INSERT INTO demandas (
                titulo, descricao, data_criacao, prioridade_id, solicitante_id,
                data_prevista_resolucao, status_id, responsavel_id, data_conclusao
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)
            ''',
            (
                titulo,
                descricao,
                data_criacao,
                prioridade_id,
                solicitante_id,
                data_prevista,
                status_id,
                responsavel_id,
            ),
        )
        
        conn.commit()
        demanda_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'status': 'sucesso',
            'mensagem': 'Demanda criada com sucesso',
            'demanda_id': demanda_id,
            'codigo': 201
        }), 201
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e),
            'codigo': 500
        }), 500


@app.route('/api/v1/demandas/<int:demanda_id>', methods=['PUT'])
@requer_autenticacao
def api_atualizar_demanda(demanda_id):
    try:
        dados = request.get_json() or {}
        
        conn = obter_conexao()
        cursor = conn.cursor()
        
        # Verificar se demanda existe
        demanda = cursor.execute(
            'SELECT id FROM demandas WHERE id = ?', (demanda_id,)
        ).fetchone()
        
        if not demanda:
            conn.close()
            return jsonify({
                'status': 'erro',
                'mensagem': f'Demanda {demanda_id} não encontrada',
                'codigo': 404
            }), 404
        
        # Preparar atualização
        campos_atualizaveis = {
            'titulo': dados.get('titulo'),
            'descricao': dados.get('descricao'),
            'prioridade_id': dados.get('prioridade_id'),
            'status_id': dados.get('status_id'),
            'responsavel_id': dados.get('responsavel_id'),
            'data_prevista_resolucao': normalizar_data_prevista(
                dados.get('data_prevista_resolucao')
            ),
        }
        
        # Remover campos None
        campos_atualizaveis = {k: v for k, v in campos_atualizaveis.items() if v is not None}
        
        if not campos_atualizaveis:
            conn.close()
            return jsonify({
                'status': 'erro',
                'mensagem': 'Nenhum campo para atualizar',
                'codigo': 400
            }), 400
        
        # Se status mudar para concluída (id 3)
        if dados.get('status_id') == 3:
            existente = cursor.execute(
                'SELECT data_conclusao FROM demandas WHERE id = ?', (demanda_id,)
            ).fetchone()
            if existente and not existente[0]:
                campos_atualizaveis['data_conclusao'] = datetime.now().strftime(
                    '%Y-%m-%d %H:%M:%S'
                )
        
        # Montar query dinâmica
        set_clause = ', '.join([f'{k} = ?' for k in campos_atualizaveis.keys()])
        valores = list(campos_atualizaveis.values()) + [demanda_id]
        
        cursor.execute(
            f'UPDATE demandas SET {set_clause} WHERE id = ?',
            valores,
        )
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'sucesso',
            'mensagem': 'Demanda atualizada com sucesso',
            'codigo': 200
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e),
            'codigo': 500
        }), 500


@app.route('/api/v1/demandas/<int:demanda_id>', methods=['DELETE'])
@requer_autenticacao
def api_deletar_demanda(demanda_id):
    try:
        conn = obter_conexao()
        cursor = conn.cursor()
        
        # Verificar se demanda existe
        demanda = cursor.execute(
            'SELECT id FROM demandas WHERE id = ?', (demanda_id,)
        ).fetchone()
        
        if not demanda:
            conn.close()
            return jsonify({
                'status': 'erro',
                'mensagem': f'Demanda {demanda_id} não encontrada',
                'codigo': 404
            }), 404
        
        cursor.execute('DELETE FROM demandas WHERE id = ?', (demanda_id,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'sucesso',
            'mensagem': 'Demanda deletada com sucesso',
            'codigo': 200
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e),
            'codigo': 500
        }), 500


@app.route('/api/v1/estatisticas', methods=['GET'])
@requer_autenticacao
def api_estatisticas():
    try:
        conn = obter_conexao()
        cursor = conn.cursor()
        
        total = cursor.execute('SELECT COUNT(*) FROM demandas').fetchone()[0]
        abertas = cursor.execute(
            'SELECT COUNT(*) FROM demandas WHERE status_id IS NULL OR status_id IN (1, 2)'
        ).fetchone()[0]
        concluidas = cursor.execute(
            'SELECT COUNT(*) FROM demandas WHERE status_id = ?', (ID_STATUS_DEMANDA_CONCLUIDA,)
        ).fetchone()[0]
        atrasadas = cursor.execute(
            f'''
            SELECT COUNT(*) FROM demandas d
            WHERE {STATUS_NAO_CONCLUIDA_D}
              AND {DATA_PREVISTA_VALIDA_D}
              AND date(d.data_prevista_resolucao) < date('now')
            ''',
        ).fetchone()[0]
        
        criticas = cursor.execute(
            f'''
            SELECT COUNT(*) FROM demandas d
            WHERE {STATUS_NAO_CONCLUIDA_D}
              AND d.prioridade_id = ?
              AND {DATA_PREVISTA_VALIDA_D}
              AND date(d.data_prevista_resolucao) < date('now')
            ''',
            (ID_PRIORIDADE_ALTA,),
        ).fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'status': 'sucesso',
            'dados': {
                'total_demandas': total,
                'demandas_abertas': abertas,
                'demandas_concluidas': concluidas,
                'demandas_atrasadas': atrasadas,
                'demandas_criticas': criticas,
                'taxa_conclusao': round((concluidas / total * 100) if total > 0 else 0, 2),
            }
        }), 200
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e),
            'codigo': 500
        }), 500


@app.route('/api/v1/saude', methods=['GET'])
def api_saude():
    return jsonify({
        'status': 'ok',
        'servico': 'Sistema de Gestão de Demandas',
        'versao': '1.0.0',
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/api/v1/autenticacao', methods=['POST'])
def api_autenticacao():
    try:
        dados = request.get_json()
        usuario = dados.get('usuario')
        senha = dados.get('senha')
        
        if validar_credenciais_api(usuario, senha):
            return jsonify({
                'autenticado': True,
                'mensagem': 'Credenciais válidas'
            }), 200
        else:
            return jsonify({
                'autenticado': False,
                'mensagem': 'Credenciais inválidas'
            }), 401
    
    except Exception as e:
        return jsonify({
            'status': 'erro',
            'mensagem': str(e)
        }), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)