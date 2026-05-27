# 📡 Documentação da API REST - SGDI

**Sistema de Gestão de Demandas Informatizadas**  
Versão 1.0.0 | API RESTful Documentada

---

## 🔐 Autenticação

Todas as rotas de API (exceto `/api/v1/saude` e `/api/v1/autenticacao`) requerem autenticação básica.

### Credenciais Padrão

- **Usuário**: `admin`
- **Senha**: `admin123`

### Métodos de Autenticação Suportados

#### 1. HTTP Basic Auth (Recomendado)

```bash
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     http://localhost:5001/api/v1/demandas
```

**Como gerar o token Base64:**
```
echo -n "admin:admin123" | base64
# Resultado: YWRtaW46YWRtaW4xMjM=
```

#### 2. JSON Body

```bash
curl -X GET \
     -H "Content-Type: application/json" \
     -d '{"usuario":"admin","senha":"admin123"}' \
     http://localhost:5001/api/v1/demandas
```

#### 3. URL Parameters

```bash
curl "http://localhost:5001/api/v1/demandas?usuario=admin&senha=admin123"
```

---

## 📋 Endpoints

### 1. Listar Demandas

**Endpoint**: `GET /api/v1/demandas`

**Descrição**: Retorna lista de todas as demandas com filtros opcionais.

**Autenticação**: ✅ Obrigatória

**Parâmetros de Query**:

| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `prioridade_id` | Integer | Filtrar por prioridade (1=Baixo, 2=Médio, 3=Alto) |
| `status_id` | Integer | Filtrar por status (1=Aberta, 2=Em andamento, 3=Concluída) |
| `solicitante_id` | Integer | Filtrar por solicitante |
| `limite` | Integer | Máximo de registros retornados (padrão: 50) |
| `deslocamento` | Integer | Número de registros a pular (padrão: 0) |

**Exemplo de Requisição**:

```bash
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     "http://localhost:5001/api/v1/demandas?prioridade_id=3&limite=10"
```

**Resposta (200 OK)**:

```json
{
  "status": "sucesso",
  "dados": [
    {
      "id": 1,
      "titulo": "Corrigir bug no login",
      "descricao": "Usuários não conseguem fazer login",
      "data_criacao": "2024-01-15 10:30:00",
      "prioridade_id": 1,
      "prioridade_descricao": "Baixo",
      "solicitante_id": 1,
      "solicitante_nome": "Pedro",
      "status_id": 3,
      "status_descricao": "Concluída",
      "responsavel_id": 1,
      "responsavel_nome": "Ana Costa",
      "data_prevista_resolucao": "2024-01-20 18:00:00",
      "data_conclusao": "2024-01-19 14:00:00",
      "eh_critica": 0
    }
  ],
  "total": 42,
  "limite": 10,
  "deslocamento": 0,
  "contador": 10
}
```

---

### 2. Obter Detalhes da Demanda

**Endpoint**: `GET /api/v1/demandas/<id>`

**Descrição**: Retorna informações detalhadas de uma demanda específica, incluindo comentários.

**Autenticação**: ✅ Obrigatória

**Parâmetros de URL**:

| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `id` | Integer | ID da demanda |

**Exemplo de Requisição**:

```bash
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     http://localhost:5001/api/v1/demandas/1
```

**Resposta (200 OK)**:

```json
{
  "status": "sucesso",
  "dados": {
    "id": 1,
    "titulo": "Corrigir bug no login",
    "descricao": "Usuários não conseguem fazer login",
    "data_criacao": "2024-01-15 10:30:00",
    "prioridade_id": 1,
    "prioridade_descricao": "Baixo",
    "solicitante_id": 1,
    "solicitante_nome": "Pedro",
    "status_id": 3,
    "status_descricao": "Concluída",
    "responsavel_id": 1,
    "responsavel_nome": "Ana Costa",
    "data_prevista_resolucao": "2024-01-20 18:00:00",
    "data_conclusao": "2024-01-19 14:00:00",
    "eh_critica": 0
  },
  "comentarios": [
    {
      "id": 1,
      "comentario": "Vou investigar esse bug",
      "data": "2024-01-15 11:00:00",
      "solicitante_id": 1
    }
  ]
}
```

**Resposta (404 Não Encontrado)**:

```json
{
  "status": "erro",
  "mensagem": "Demanda 999 não encontrada",
  "codigo": 404
}
```

---

### 3. Criar Demanda

**Endpoint**: `POST /api/v1/demandas`

**Descrição**: Cria uma nova demanda no sistema.

**Autenticação**: ✅ Obrigatória

**Content-Type**: `application/json`

**Corpo da Requisição**:

```json
{
  "titulo": "Título obrigatório",
  "descricao": "Descrição opcional",
  "solicitante_id": 1,
  "prioridade_id": 2,
  "status_id": 1,
  "responsavel_id": 1,
  "data_prevista_resolucao": "2024-02-15 18:00:00"
}
```

**Campos**:

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-----------|-----------|
| `titulo` | String | ✅ | Título da demanda |
| `descricao` | String | ❌ | Descrição detalhada |
| `solicitante_id` | Integer | ❌ | ID do solicitante |
| `prioridade_id` | Integer | ❌ | ID da prioridade (1=Baixo, 2=Médio, 3=Alto) |
| `status_id` | Integer | ❌ | ID do status (1=Aberta, 2=Em andamento, 3=Concluída) |
| `responsavel_id` | Integer | ❌ | ID do responsável |
| `data_prevista_resolucao` | String | ❌ | Data prevista (formato: YYYY-MM-DD HH:MM:SS) |

**Exemplo de Requisição**:

```bash
curl -X POST \
     -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     -H "Content-Type: application/json" \
     -d '{
       "titulo": "Implementar autenticação 2FA",
       "descricao": "Adicionar camada extra de segurança",
       "solicitante_id": 1,
       "prioridade_id": 3,
       "status_id": 1
     }' \
     http://localhost:5001/api/v1/demandas
```

**Resposta (201 Criado)**:

```json
{
  "status": "sucesso",
  "mensagem": "Demanda criada com sucesso",
  "demanda_id": 45,
  "codigo": 201
}
```

**Resposta (400 Erro)**:

```json
{
  "status": "erro",
  "mensagem": "Título é obrigatório",
  "codigo": 400
}
```

---

### 4. Atualizar Demanda

**Endpoint**: `PUT /api/v1/demandas/<id>`

**Descrição**: Atualiza informações de uma demanda existente.

**Autenticação**: ✅ Obrigatória

**Content-Type**: `application/json`

**Parâmetros de URL**:

| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `id` | Integer | ID da demanda |

**Corpo da Requisição** (todos os campos opcionais):

```json
{
  "titulo": "Novo título",
  "descricao": "Nova descrição",
  "prioridade_id": 3,
  "status_id": 2,
  "responsavel_id": 2,
  "data_prevista_resolucao": "2024-02-20 18:00:00"
}
```

**Exemplo de Requisição**:

```bash
curl -X PUT \
     -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     -H "Content-Type: application/json" \
     -d '{
       "status_id": 2,
       "responsavel_id": 1
     }' \
     http://localhost:5001/api/v1/demandas/1
```

**Resposta (200 OK)**:

```json
{
  "status": "sucesso",
  "mensagem": "Demanda atualizada com sucesso",
  "codigo": 200
}
```

**Resposta (404 Não Encontrado)**:

```json
{
  "status": "erro",
  "mensagem": "Demanda 999 não encontrada",
  "codigo": 404
}
```

---

### 5. Deletar Demanda

**Endpoint**: `DELETE /api/v1/demandas/<id>`

**Descrição**: Remove uma demanda do sistema.

**Autenticação**: ✅ Obrigatória

**Parâmetros de URL**:

| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `id` | Integer | ID da demanda |

**Exemplo de Requisição**:

```bash
curl -X DELETE \
     -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     http://localhost:5001/api/v1/demandas/1
```

**Resposta (200 OK)**:

```json
{
  "status": "sucesso",
  "mensagem": "Demanda deletada com sucesso",
  "codigo": 200
}
```

---

### 6. Obter Estatísticas

**Endpoint**: `GET /api/v1/estatisticas`

**Descrição**: Retorna estatísticas gerais do sistema (total, abertas, concluídas, etc).

**Autenticação**: ✅ Obrigatória

**Exemplo de Requisição**:

```bash
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
     http://localhost:5001/api/v1/estatisticas
```

**Resposta (200 OK)**:

```json
{
  "status": "sucesso",
  "dados": {
    "total_demandas": 42,
    "demandas_abertas": 15,
    "demandas_concluidas": 25,
    "demandas_atrasadas": 2,
    "demandas_criticas": 1,
    "taxa_conclusao": 59.52
  }
}
```

---

### 7. Verificar Saúde da API

**Endpoint**: `GET /api/v1/saude`

**Descrição**: Verifica o status da API (health check). Sem autenticação.

**Autenticação**: ❌ Não requerida

**Exemplo de Requisição**:

```bash
curl http://localhost:5001/api/v1/saude
```

**Resposta (200 OK)**:

```json
{
  "status": "ok",
  "servico": "Sistema de Gestão de Demandas",
  "versao": "1.0.0",
  "timestamp": "2024-01-20T15:30:45.123456"
}
```

---

### 8. Validar Autenticação

**Endpoint**: `POST /api/v1/autenticacao`

**Descrição**: Valida as credenciais do usuário sem acessar recursos protegidos.

**Autenticação**: ❌ Não requerida

**Content-Type**: `application/json`

**Corpo da Requisição**:

```json
{
  "usuario": "admin",
  "senha": "admin123"
}
```

**Exemplo de Requisição**:

```bash
curl -X POST \
     -H "Content-Type: application/json" \
     -d '{"usuario":"admin","senha":"admin123"}' \
     http://localhost:5001/api/v1/autenticacao
```

**Resposta (200 OK)**:

```json
{
  "autenticado": true,
  "mensagem": "Credenciais válidas"
}
```

**Resposta (401 Não Autorizado)**:

```json
{
  "autenticado": false,
  "mensagem": "Credenciais inválidas"
}
```

---

## 🔄 Códigos de Status HTTP

| Código | Significado |
|--------|-------------|
| `200` | OK - Requisição bem-sucedida |
| `201` | Criado - Recurso criado com sucesso |
| `400` | Erro na Requisição - Dados inválidos |
| `401` | Não Autorizado - Credenciais inválidas |
| `404` | Não Encontrado - Recurso não existe |
| `500` | Erro Interno - Erro no servidor |

---

## 🛠️ Estrutura de Resposta

### Resposta de Sucesso

```json
{
  "status": "sucesso",
  "dados": {},
  "codigo": 200
}
```

### Resposta de Erro

```json
{
  "status": "erro",
  "mensagem": "Descrição do erro",
  "codigo": 400
}
```

---

## 📊 Modelo de Dados - Demanda

```json
{
  "id": 1,
  "titulo": "String",
  "descricao": "String",
  "data_criacao": "2024-01-15 10:30:00",
  "data_prevista_resolucao": "2024-01-20 18:00:00",
  "data_conclusao": "2024-01-19 14:00:00",
  "prioridade_id": 1,
  "prioridade_descricao": "Baixo",
  "status_id": 3,
  "status_descricao": "Concluída",
  "solicitante_id": 1,
  "solicitante_nome": "Pedro",
  "responsavel_id": 1,
  "responsavel_nome": "Ana Costa",
  "eh_critica": 0
}
```

### Valores de Referência

**Prioridades**:
- `1` = Baixo
- `2` = Médio
- `3` = Alto

**Status**:
- `1` = Aberta
- `2` = Em andamento
- `3` = Concluída

---

## 🚀 Casos de Uso Comuns

### Integração com Sistema Externo

1. **Verificar disponibilidade da API**:
   ```bash
   curl http://localhost:5001/api/v1/saude
   ```

2. **Autenticar**:
   ```bash
   curl -X POST -H "Content-Type: application/json" \
        -d '{"usuario":"admin","senha":"admin123"}' \
        http://localhost:5001/api/v1/autenticacao
   ```

3. **Buscar demandas críticas**:
   ```bash
   curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
        "http://localhost:5001/api/v1/demandas?status_id=1&prioridade_id=3"
   ```

4. **Criar nova demanda**:
   ```bash
   curl -X POST -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
        -H "Content-Type: application/json" \
        -d '{"titulo":"Nova demanda","solicitante_id":1}' \
        http://localhost:5001/api/v1/demandas
   ```

---

## 📌 Notas Importantes

- **Autenticação**: Use Basic Auth para integração com sistemas externos
- **Limite de Registros**: Máximo de 50 por página por padrão
- **Paginação**: Use `deslocamento` e `limite` para navegar entre resultados
- **Formato de Data**: Sempre use `YYYY-MM-DD HH:MM:SS`
- **CORS**: Configure conforme necessário para aplicações web frontend

---

## 🔒 Segurança

⚠️ **IMPORTANTE**: A implementação atual usa validação básica. Para produção:

1. Altere a senha padrão
2. Implemente HTTPS/SSL
3. Considere usar JWT tokens ao invés de Basic Auth
4. Implemente rate limiting
5. Adicione logging de acessos

---

**Documentação Atualizada**: 26/05/2024  
**Versão**: 1.0.0
