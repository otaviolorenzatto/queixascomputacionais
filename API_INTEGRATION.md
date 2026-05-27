# 🔐 AUTENTICAÇÃO E INTEGRAÇÃO API

Guia completo para autenticação e integração com a API REST do Sistema de Gestão de Demandas Informatizadas (SGDI).

---

## 📚 Documentação Disponível

1. **[API_DOCUMENTATION.md](API_DOCUMENTATION.md)** - Referência completa de todos os endpoints
2. **[API_EXAMPLES.md](API_EXAMPLES.md)** - Exemplos práticos com cURL e Python

---

## 🚀 Quick Start

### 1. Verificar a API

```bash
curl http://localhost:5001/api/v1/saude
```

### 2. Autenticar

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"usuario":"admin","senha":"admin123"}' \
  http://localhost:5001/api/v1/autenticacao
```

### 3. Listar Demandas

```bash
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  http://localhost:5001/api/v1/demandas
```

---

## 🔑 Credenciais Padrão

- **Usuário**: `admin`
- **Senha**: `admin123`

⚠️ **Altere estas credenciais em produção!**

---

## 🔐 Segurança

### Autenticação Suportada

1. **HTTP Basic Auth** (Recomendado)
   ```bash
   Authorization: Basic base64(usuario:senha)
   ```

2. **JSON Body**
   ```json
   {"usuario":"admin","senha":"admin123"}
   ```

3. **URL Parameters**
   ```
   ?usuario=admin&senha=admin123
   ```

### Melhorias de Segurança Recomendadas

- [ ] Alterar senha padrão do usuário admin
- [ ] Configurar HTTPS/SSL
- [ ] Implementar rate limiting
- [ ] Adicionar logging de acessos
- [ ] Implementar JWT tokens para sessões
- [ ] Adicionar CORS configuration

---

## 📋 Estrutura do Banco de Dados

### Tabela: `usuarios`

```sql
CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT UNIQUE NOT NULL,
    senha TEXT NOT NULL,
    ativo BOOLEAN DEFAULT 1,
    data_criacao TEXT
)
```

**Registro Padrão**:
```sql
INSERT INTO usuarios (usuario, senha, ativo, data_criacao) 
VALUES ('admin', 'admin123', 1, '2024-05-26 00:00:00')
```

---

## 🔗 Endpoints Disponíveis

### Autenticação Aberta (Sem Autenticação)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/v1/saude` | Health check da API |
| `POST` | `/api/v1/autenticacao` | Validar credenciais |

### Demandas (Com Autenticação)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/v1/demandas` | Listar demandas |
| `GET` | `/api/v1/demandas/<id>` | Obter demanda |
| `POST` | `/api/v1/demandas` | Criar demanda |
| `PUT` | `/api/v1/demandas/<id>` | Atualizar demanda |
| `DELETE` | `/api/v1/demandas/<id>` | Deletar demanda |

### Relatórios (Com Autenticação)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/v1/estatisticas` | Estatísticas gerais |

---

## 💡 Casos de Uso

### Caso 1: Portal de Demandas Integrado

Um portal de autoatendimento precisa:
1. Autenticar usuários
2. Criar novas demandas
3. Consultar status

```bash
# 1. Autenticar
curl -X POST -H "Content-Type: application/json" \
  -d '{"usuario":"admin","senha":"admin123"}' \
  http://localhost:5001/api/v1/autenticacao

# 2. Criar demanda
curl -X POST -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  -H "Content-Type: application/json" \
  -d '{"titulo":"Nova solicitação","solicitante_id":1}' \
  http://localhost:5001/api/v1/demandas

# 3. Consultar status
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  http://localhost:5001/api/v1/demandas/1
```

### Caso 2: Dashboard Externo

Um dashboard precisa atualizar em tempo real:

```bash
# Atualizar a cada 1 minuto
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  http://localhost:5001/api/v1/estatisticas
```

### Caso 3: Automação de Processo

Um script automatizado escalona demandas:

```bash
# Buscar demandas críticas abertas
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  "http://localhost:5001/api/v1/demandas?prioridade_id=3&status_id=1" \
  | jq '.dados[] | select(.eh_critica==1)'

# Atualizar para "Em Andamento" e assinar
curl -X PUT -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  -H "Content-Type: application/json" \
  -d '{"status_id":2,"responsavel_id":1}' \
  http://localhost:5001/api/v1/demandas/1
```

---

## 📊 Formatos de Dados

### Resposta de Sucesso

```json
{
  "status": "sucesso",
  "dados": [...],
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

## 🛠️ Ferramentas Recomendadas

### Para Testar

- **Postman**: Interface gráfica para requisições HTTP
- **Insomnia**: Cliente REST alternativo
- **Thunder Client**: Extensão VS Code
- **cURL**: Linha de comando

### Para Integração

- **Python requests**: Biblioteca HTTP simples
- **Node.js axios**: Cliente HTTP para Node
- **Java HttpClient**: Cliente nativo Java 11+
- **C# HttpClient**: Cliente nativo .NET

---

## 📝 Script Python para Automação

```python
#!/usr/bin/env python3

import requests
from requests.auth import HTTPBasicAuth
import json

class SGDIAutomacao:
    def __init__(self):
        self.base_url = "http://localhost:5001"
        self.auth = HTTPBasicAuth('admin', 'admin123')
    
    def processar_demandas_criticas(self):
        """Processa todas as demandas críticas"""
        
        # 1. Buscar críticas
        response = requests.get(
            f"{self.base_url}/api/v1/demandas",
            auth=self.auth,
            params={'prioridade_id': 3, 'status_id': 1}
        )
        
        if response.status_code != 200:
            print("Erro ao buscar demandas")
            return
        
        demandas = response.json()['dados']
        print(f"Encontradas {len(demandas)} demanda(s) crítica(s)")
        
        # 2. Processar cada uma
        for demanda in demandas:
            print(f"\nProcessando: {demanda['titulo']}")
            
            # Atualizar status
            response = requests.put(
                f"{self.base_url}/api/v1/demandas/{demanda['id']}",
                auth=self.auth,
                json={
                    'status_id': 2,  # Em andamento
                    'responsavel_id': 1
                }
            )
            
            if response.status_code == 200:
                print("✓ Status atualizado para 'Em Andamento'")
            else:
                print("✗ Erro ao atualizar status")

if __name__ == "__main__":
    auto = SGDIAutomacao()
    auto.processar_demandas_criticas()
```

---

## 🐛 Troubleshooting

### Erro 401 - Não Autorizado

```
"mensagem": "Credenciais inválidas"
```

**Solução**: Verifique usuário e senha

```bash
# Testar credenciais
curl -X POST -H "Content-Type: application/json" \
  -d '{"usuario":"admin","senha":"admin123"}' \
  http://localhost:5001/api/v1/autenticacao
```

### Erro 404 - Não Encontrado

```
"mensagem": "Demanda 999 não encontrada"
```

**Solução**: Verifique o ID da demanda

```bash
# Listar IDs válidos
curl -H "Authorization: Basic YWRtaW46YWRtaW4xMjM=" \
  "http://localhost:5001/api/v1/demandas?limite=5" | jq '.dados[].id'
```

### Erro de Conexão

```
Connection refused
```

**Solução**: Verifique se a aplicação está rodando

```bash
# Verificar status
curl http://localhost:5001/api/v1/saude

# Se retornar erro, inicie a aplicação
python app.py
```

---

## 📞 Suporte

Para dúvidas sobre integração:

1. Consulte [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
2. Veja exemplos em [API_EXAMPLES.md](API_EXAMPLES.md)
3. Teste endpoints com cURL antes de integrar
4. Verifique logs da aplicação para erros detalhados

---

**Versão**: 1.0.0  
**Última Atualização**: 26/05/2024
