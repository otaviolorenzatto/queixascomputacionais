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
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    if prioridade_filtro:
        demandas = cursor.execute(
            'SELECT d.*, p.descricao FROM demandas d LEFT JOIN prioridade p ON d.prioridade_id = p.id WHERE d.prioridade_id = ?',
            (prioridade_filtro,)
        ).fetchall()
    else:
        demandas = cursor.execute(
            'SELECT d.*, p.descricao FROM demandas d LEFT JOIN prioridade p ON d.prioridade_id = p.id'
        ).fetchall()
    conn.close()
    return render_template('index.html', demandas=demandas, prioridades=prioridades, filtro_ativo=prioridade_filtro)


@app.route('/nova_demanda', methods=['GET', 'POST'])
def nova_demanda():
    if request.method == 'POST':
        titulo = request.form['titulo']
        descricao = request.form['descricao']
        solicitante = request.form['solicitante']
        prioridade_id = request.form['prioridade_id']

        conn = sqlite3.connect('demandas.db')
        cursor = conn.cursor()

        data_criacao = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute(
            "INSERT INTO demandas (titulo, descricao, solicitante, data_criacao, prioridade_id) VALUES (?, ?, ?, ?, ?)",
            (titulo, descricao, solicitante, data_criacao, prioridade_id))
        conn.commit()
        conn.close()

        flash('Salvo!')
        return redirect('/')

    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    conn.close()
    return render_template('nova_demanda.html', prioridades=prioridades)


@app.route('/editar/<id>', methods=['GET', 'POST'])
def editar(id):
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()

    if request.method == 'POST':
        titulo = request.form['titulo']
        descricao = request.form['descricao']
        solicitante = request.form['solicitante']
        prioridade_id = request.form['prioridade_id']

        cursor.execute(
            f"UPDATE demandas SET titulo='{titulo}', descricao='{descricao}', solicitante='{solicitante}', prioridade_id={prioridade_id} WHERE id={id}")
        conn.commit()
        conn.close()
        return redirect('/')

    demanda = cursor.execute(f'SELECT * FROM demandas WHERE id={id}').fetchone()
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    conn.close()
    return render_template('editar.html', demanda=demanda, prioridades=prioridades)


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
    prioridades = cursor.execute('SELECT * FROM prioridade').fetchall()
    resultados = cursor.execute(
        f"SELECT d.*, p.descricao FROM demandas d LEFT JOIN prioridade p ON d.prioridade_id = p.id WHERE d.titulo LIKE '%{termo}%'"
    ).fetchall()
    conn.close()
    return render_template('index.html', demandas=resultados, prioridades=prioridades)


# @app.route('/admin')
# def admin():
#     return 'Área administrativa'

@app.route('/detalhes/<id>')
def detalhes(id):
    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    demanda = cursor.execute(f'SELECT * FROM demandas WHERE id={id}').fetchone()

    comentarios = cursor.execute(f'SELECT * FROM comentarios WHERE demanda_id={id}').fetchall()
    conn.close()

    return render_template('detalhes.html', demanda=demanda, comentarios=comentarios)


@app.route('/adicionar_comentario/<demanda_id>', methods=['POST'])
def adicionar_comentario(demanda_id):
    comentario = request.form['comentario']
    autor = request.form['autor']

    conn = sqlite3.connect('demandas.db')
    cursor = conn.cursor()
    cursor.execute(
        f"INSERT INTO comentarios (demanda_id, comentario, autor, data) VALUES ({demanda_id}, '{comentario}', '{autor}', '{datetime.now()}')")
    conn.commit()
    conn.close()

    return redirect(f'/detalhes/{demanda_id}')


def calcular_prazo(data_inicio):
    return "30 dias"


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)