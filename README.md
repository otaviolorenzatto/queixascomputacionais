# 📊 SGDI - Sistema de Gestão de Demandas Informatizadas

Sistema completo para gerenciar demandas internas com **API REST Documentada** para integração com sistemas externos.

---

## 🚀 Quick Start

### Instalação

```bash
# Instalar dependências
pip install -r requirements.txt

# Inicializar banco de dados
python init_db.py

# Iniciar aplicação
python app.py
```

Acesse: **http://localhost:5001**

---

## ✨ Funcionalidades

### 🖥️ Interface Web

- ✅ Criar, editar e deletar demandas
- ✅ Gerenciar solicitantes e responsáveis
- ✅ Sistema de comentários
- ✅ Painel gerencial com KPIs
- ✅ Gráficos de demandas por status/prioridade
- ✅ Relatórios em PDF de demandas críticas
- ✅ Busca avançada com filtros

### 🔗 API REST

- ✅ Autenticação básica com usuário/senha
- ✅ CRUD completo de demandas
- ✅ Filtros e paginação
- ✅ Estatísticas em tempo real
- ✅ Health check da API
- ✅ Documentação completa e exemplos

---

## 📚 Documentação de APIs

### Guias Disponíveis

1. **[API_DOCUMENTATION.md](API_DOCUMENTATION.md)** - Referência técnica completa de todos os endpoints
2. **[API_INTEGRATION.md](API_INTEGRATION.md)** - Guia de integração com casos de uso

### Acesso Rápido

#### Verificar Status da API

```bash
curl http://localhost:5001/api/v1/saude
```

#### Listar Demandas

```bash
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  http://localhost:5001/api/v1/demandas
```

#### Criar Demanda

```bash
curl -X POST \
  -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  -H "Content-Type: application/json" \
  -d '{
    "titulo": "Nova demanda",
    "descricao": "Descrição",
    "solicitante_id": 1,
    "prioridade_id": 2
  }' \
  http://localhost:5001/api/v1/demandas
```

---

## 🔐 Autenticação

### Credenciais Padrão

| Campo | Valor |
|-------|-------|
| **Usuário** | `admin` |
| **Senha** | `admin123` |

⚠️ **Altere em produção!**

### Métodos Suportados

- HTTP Basic Auth (recomendado)
- JSON Body
- URL Parameters

---

## 🗄️ Estrutura do Banco de Dados

```
demandas.db (SQLite)
├── usuarios (novo)
│   ├── id
│   ├── usuario
│   ├── senha
│   ├── ativo
│   └── data_criacao
├── demandas
│   ├── id
│   ├── titulo
│   ├── descricao
│   ├── data_criacao
│   ├── data_prevista_resolucao
│   ├── data_conclusao
│   ├── prioridade_id
│   ├── status_id
│   ├── solicitante_id
│   └── responsavel_id
├── prioridade
├── status_demanda
├── solicitante
├── responsavel
└── comentarios
```

---

## 📋 Endpoints da API

### Sem Autenticação
- `GET /api/v1/saude` - Health check
- `POST /api/v1/autenticacao` - Validar credenciais

### Com Autenticação
- `GET /api/v1/demandas` - Listar
- `GET /api/v1/demandas/<id>` - Obter
- `POST /api/v1/demandas` - Criar
- `PUT /api/v1/demandas/<id>` - Atualizar
- `DELETE /api/v1/demandas/<id>` - Deletar
- `GET /api/v1/estatisticas` - Estatísticas

---

## 🛠️ Tecnologias

| Tecnologia | Versão | Uso |
|-----------|--------|-----|
| Python | 3.8+ | Backend |
| Flask | 2.3.0 | Framework Web |
| SQLite | 3 | Banco de dados |
| ReportLab | 4.0.7 | Geração de PDF |
| Requests | (requests) | Testes API |

---

## 📁 Estrutura do Projeto

```
queixascomputacionais/
├── app.py                      # Aplicação principal com rotas
├── init_db.py                  # Inicialização do banco
├── requirements.txt            # Dependências Python
├── demandas.db                 # Banco de dados (gerado)
│
├── API_DOCUMENTATION.md        # Referência técnica (NEW)
├── API_EXAMPLES.md             # Exemplos práticos (NEW)
├── API_INTEGRATION.md          # Guia de integração (NEW)
├── README.md                   # Este arquivo
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── detalhes.html
│   ├── editar.html
│   ├── nova_demanda.html
│   ├── novo_solicitante.html
│   ├── painel_gerencial.html
│   └── graficos_demandas.html
│
├── static/
│   └── style.css
│
└── assets/
```

---

## 💡 Casos de Uso de Integração

### 1. Dashboard Externo

Integrar dados de demandas em um painel gerencial externo:

```bash
# Atualizar estatísticas a cada 5 minutos
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  http://localhost:5001/api/v1/estatisticas
```

### 2. Sistema de Autoatendimento

Portal onde usuários criam e acompanham demandas:

```bash
# Criar nova demanda
curl -X POST -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  -H "Content-Type: application/json" \
  -d '{"titulo":"Suporte","solicitante_id":1}' \
  http://localhost:5001/api/v1/demandas
```

### 3. Automação

Script que processa demandas automaticamente:

```bash
# Buscar críticas
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  "http://localhost:5001/api/v1/demandas?prioridade_id=3&status_id=1"
```

---

## 🔒 Segurança

### Implementado

- ✅ Autenticação básica com usuário/senha
- ✅ Tabela de usuários no banco
- ✅ Validação em todas as rotas de API
- ✅ Proteção contra SQL injection (prepared statements)

### Recomendações para Produção

- [ ] Alterar credenciais padrão
- [ ] Configurar HTTPS/SSL
- [ ] Implementar rate limiting
- [ ] Adicionar logging detalhado
- [ ] Usar JWT tokens para sessões
- [ ] Configurar CORS adequadamente
- [ ] Implementar backups automáticos

---

## 🧪 Testando a API

### Com cURL

```bash
# 1. Verificar saúde
curl http://localhost:5001/api/v1/saude

# 2. Testar autenticação
curl -X POST -H "Content-Type: application/json" \
  -d '{"usuario":"admin","senha":"admin123"}' \
  http://localhost:5001/api/v1/autenticacao

# 3. Listar demandas
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  http://localhost:5001/api/v1/demandas
```

### Com Python

```python
import requests
from requests.auth import HTTPBasicAuth

# Listar demandas
response = requests.get(
    'http://localhost:5001/api/v1/demandas',
    auth=HTTPBasicAuth('admin', 'admin123')
)
print(response.json())
```

---

## 📊 Funcionalidades Implementadas

### Versão 1.0.0

- ✅ Sistema de gestão de demandas web
- ✅ Banco de dados SQLite
- ✅ Autenticação de usuários
- ✅ API REST documentada
- ✅ Paginação e filtros
- ✅ Estatísticas em tempo real
- ✅ Relatórios em PDF
- ✅ Sistema de comentários

---

## 🐛 Troubleshooting

### Erro: "Banco de dados bloqueado"

```bash
# Remova o banco e reinicialize
rm demandas.db
python init_db.py
python app.py
```

### Erro: "Porta 5001 em uso"

```bash
# Altere a porta no app.py
app.run(debug=True, host='0.0.0.0', port=5002)
```

### Erro de Autenticação API (401)

Verifique as credenciais:
```bash
# Testar credenciais
curl -X POST -H "Content-Type: application/json" \
  -d '{"usuario":"admin","senha":"admin123"}' \
  http://localhost:5001/api/v1/autenticacao
```

---

## 📞 Suporte e Documentação

- **API Completa**: [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- **Guia de Integração**: [API_INTEGRATION.md](API_INTEGRATION.md)

