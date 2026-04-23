from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = '123456'


@app.template_filter('formatar_data')
def formatar_data(value):
    if not value:
        return '—'
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d'):
        try:
            dt = datetime.strptime(str(value), fmt)
            return dt.strftime('%d/%m/%Y %H:%M')
        except ValueError:
            continue
    return str(value)


def get_db():
    conn = sqlite3.connect('demandas.db')
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def index():
    prioridade_filtro = request.args.get('prioridade')
    solicitante_filtro = request.args.get('solicitante')

    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    solicitantes = cursor.execute('SELECT * FROM solicitante ORDER BY nome').fetchall()

    query = '''SELECT d.*, p.descricao, s.nome FROM demandas d 
               LEFT JOIN prioridade p ON d.prioridade_id = p.id 
               LEFT JOIN solicitante s ON d.solicitante_id = s.id
               WHERE 1=1'''
    params = []

    if prioridade_filtro:
        query += ' AND d.prioridade_id = ?'
        params.append(prioridade_filtro)

    if solicitante_filtro:
        query += ' AND d.solicitante_id = ?'
        params.append(solicitante_filtro)

    demandas = cursor.execute(query, params).fetchall()
    conn.close()

    return render_template(
        'index.html',
        demandas=demandas,
        prioridades=prioridades,
        solicitantes=solicitantes,
        filtro_ativo=prioridade_filtro,
        solicitante_filtro_ativo=solicitante_filtro
    )


@app.route('/nova_demanda', methods=['GET', 'POST'])
def nova_demanda():
    if request.method == 'POST':
        titulo = request.form['titulo']
        descricao = request.form['descricao']
        solicitante_id = request.form['solicitante_id']
        prioridade_id = request.form['prioridade_id']

        conn = sqlite3.connect('demandas.db')
        cursor = conn.cursor()

        data_criacao = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute(
            "INSERT INTO demandas (titulo, descricao, data_criacao, prioridade_id, solicitante_id) VALUES (?, ?, ?, ?, ?)",
            (titulo, descricao, data_criacao, prioridade_id, solicitante_id))
        conn.commit()
        conn.close()

        flash('Salvo!')
        return redirect('/')

    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    solicitantes = cursor.execute('SELECT * FROM solicitante').fetchall()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    conn.close()
    return render_template('nova_demanda.html', prioridades=prioridades, solicitantes=solicitantes)


@app.route('/editar/<id>', methods=['GET', 'POST'])
def editar(id):
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()

    if request.method == 'POST':
        titulo = request.form['titulo']
        descricao = request.form['descricao']
        solicitante_id = request.form['solicitante_id']
        prioridade_id = request.form['prioridade_id']

        cursor.execute(
            f"UPDATE demandas SET titulo='{titulo}', descricao='{descricao}', solicitante_id='{solicitante_id}', prioridade_id={prioridade_id} WHERE id={id}")
        conn.commit()
        conn.close()
        return redirect('/')

    demanda = cursor.execute(f'SELECT d.*, s.nome FROM demandas d JOIN solicitante s ON s.id = d.solicitante_id WHERE d.id={id}').fetchone()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    solicitantes = cursor.execute('SELECT * FROM solicitante').fetchall()
    conn.close()
    return render_template('editar.html', demanda=demanda, prioridades=prioridades, solicitantes=solicitantes)


@app.route('/deletar/<id>')
def deletar(id):
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    cursor.execute(f'DELETE FROM demandas WHERE id={id}')
    conn.commit()
    conn.close()
    flash('Deletado!')
    return redirect('/')


@app.route('/buscar')
def buscar():
    termo = request.args.get('q')
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    solicitantes = cursor.execute('SELECT * FROM solicitante').fetchall()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    resultados = cursor.execute(
        f"""SELECT d.*, p.descricao, s.nome
        FROM demandas d 
        LEFT JOIN prioridade p ON d.prioridade_id = p.id 
        LEFT JOIN solicitante s ON s.id = d.solicitante_id
        WHERE d.titulo LIKE '%{termo}%'"""
    ).fetchall()
    conn.close()
    return render_template('index.html', demandas=resultados, prioridades=prioridades, solicitantes=solicitantes)


@app.route('/detalhes/<id>')
def detalhes(id):
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    demanda = cursor.execute(f'SELECT d.*, s.nome FROM demandas d JOIN solicitante s ON s.id = d.solicitante_id WHERE d.id={id}').fetchone()
    solicitantes = cursor.execute('SELECT * FROM solicitante').fetchall()
    comentarios = cursor.execute(f"""SELECT comentarios.*, s.nome 
    FROM comentarios 
    LEFT JOIN solicitante s ON s.id = comentarios.solicitante_id 
    WHERE demanda_id={id}""").fetchall()
    conn.close()

    return render_template('detalhes.html', demanda=demanda, comentarios=comentarios, solicitantes=solicitantes)


@app.route('/adicionar_comentario/<demanda_id>', methods=['POST'])
def adicionar_comentario(demanda_id):
    comentario = request.form['comentario']
    solicitante_id = request.form['solicitante_id']

    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    cursor.execute(
        f"INSERT INTO comentarios (demanda_id, comentario, data, solicitante_id) VALUES ({demanda_id}, '{comentario}', '{datetime.now()}',  '{solicitante_id}')")
    conn.commit()
    conn.close()

    return redirect(f'/detalhes/{demanda_id}')


@app.route('/novo_solicitante', methods=['GET', 'POST'])
def novo_solicitante():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        funcao = request.form['funcao']
        setor = request.form['setor']

        conn = sqlite3.connect('demandas.db')
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO solicitante (nome, email, funcao, setor) VALUES (?, ?, ?, ?)",
                (nome, email, funcao, setor))
            conn.commit()
            conn.close()
            flash('Solicitante cadastrado com sucesso!')
            return redirect('/')
        except sqlite3.IntegrityError:
            conn.close()
            flash('Email já cadastrado!')
            return redirect('/novo_solicitante')

    return render_template('novo_solicitante.html')


def calcular_prazo(data_inicio):
    return "30 dias"


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)