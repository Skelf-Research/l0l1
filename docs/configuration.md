# Configuration

l0l1 can be configured via environment variables or a `.env` file.

## AI Provider Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `L0L1_AI_PROVIDER` | `openai` | AI provider: `openai`, `anthropic`, `azure` or `bedrock` |
| `OPENAI_API_KEY` | - | OpenAI API key |
| `ANTHROPIC_API_KEY` | - | Anthropic API key |
| `L0L1_COMPLETION_MODEL` | `gpt-4o-mini` | Model for completions |
| `L0L1_EMBEDDING_MODEL` | `text-embedding-3-small` | Model for embeddings |
| `L0L1_OPENAI_BASE_URL` | SDK default | OpenAI-compatible API root, including the path prefix |
| `L0L1_ANTHROPIC_BASE_URL` | SDK default | Anthropic API root, before `/v1/messages` |

### Choosing an endpoint

Use a key issued by the endpoint you select. Changing the URL changes who
receives both the key and the SQL. Use HTTPS for remote services. Remove
unused SDK environment overrides before testing a new configuration.

For an OpenAI-compatible server, set `L0L1_AI_PROVIDER=openai` and supply
the root once. Both chat and embeddings use that root. For example, for
a local server with two installed models, replace the model IDs below
with their exact local names. Use a dummy key only for an unauthenticated
loopback server.

```sh
export L0L1_AI_PROVIDER=openai
export L0L1_OPENAI_BASE_URL=http://127.0.0.1:11434/v1
export OPENAI_API_KEY=local-placeholder
export L0L1_COMPLETION_MODEL=local-chat
export L0L1_EMBEDDING_MODEL=local-embed
l0l1 explain 'SELECT 1'
```

If the server implements only chat, embedding operations will fail there.
Changing the chat model alone cannot add embedding support.

- **Azure OpenAI v1** can use the same OpenAI configuration with the resource's
  `/openai/v1` root and deployment names for the models. For versioned Azure
  APIs, use `L0L1_AI_PROVIDER=azure`, `AZURE_OPENAI_API_KEY`,
  `L0L1_AZURE_ENDPOINT` (resource root), `L0L1_AZURE_API_VERSION` and
  `L0L1_AZURE_DEPLOYMENT`. Set `L0L1_AZURE_EMBEDDING_DEPLOYMENT` separately
  before using embeddings. Both deployments must belong to that resource.
- **Anthropic** uses `L0L1_AI_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`,
  `L0L1_COMPLETION_MODEL` and optionally `L0L1_ANTHROPIC_BASE_URL`.
- **Amazon Bedrock** uses `L0L1_AI_PROVIDER=bedrock`. Install the Anthropic
  SDK's Bedrock extra (for example, run `uv run --with 'anthropic[bedrock]' l0l1 explain 'SELECT 1'`).
  Set `AWS_REGION` and `L0L1_COMPLETION_MODEL` to a supported region and
  Claude model or inference profile ID. The SDK uses the AWS credential chain.

For Bedrock and custom Anthropic routes, embeddings require an explicit
`L0L1_OPENAI_BASE_URL` plus `OPENAI_API_KEY` for an approved embedding service.
For the standard Anthropic configuration, setting `OPENAI_API_KEY` alone
still enables the existing OpenAI embedding fallback. Set the embedding
root explicitly to keep this traffic on a gateway.

### Data sent to the model provider

The CLI passes these inputs as text. No query result rows are collected
by these commands. SQL literals, comments, schema contents and error
messages can all contain sensitive information.

| Command | Inputs sent to the provider | Masking before sending |
|---|---|---|
| `validate`, `explain` | SQL and optional schema file contents | None |
| `complete` | Partial SQL and optional schema file contents | None |
| `correct` | SQL, optional error message and optional schema file contents | None |
| `check-pii` | None. Detection and optional anonymization run locally. | No model request |

Run `check-pii --anonymize` separately and review the resulting text before
submitting it. This does not change the original query or schema file.
API validation can report PII findings but still passes the original query
to the model. Learning operations that generate embeddings can send query
text separately to the configured embedding service.

## Database Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./l0l1.db` | Main database URL |
| `L0L1_VECTOR_DB_PATH` | `./data/vector` | Vector database path |
| `L0L1_KNOWLEDGE_GRAPH_PATH` | `./data/kg` | Knowledge graph path |

## Feature Flags

| Variable | Default | Description |
|----------|---------|-------------|
| `L0L1_ENABLE_PII_DETECTION` | `true` | Enable PII detection |
| `L0L1_ENABLE_LEARNING` | `true` | Enable continuous learning |
| `L0L1_LEARNING_THRESHOLD` | `0.8` | Similarity threshold for learning |

## Server Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `L0L1_API_HOST` | `0.0.0.0` | API server host |
| `L0L1_API_PORT` | `8000` | API server port |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis for background tasks |

## Workspace Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `L0L1_WORKSPACE_DIR` | `./workspaces` | Workspace storage directory |
| `L0L1_DEFAULT_WORKSPACE` | `default` | Default workspace name |

## Example .env File

```bash
# AI Configuration
L0L1_AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
L0L1_COMPLETION_MODEL=gpt-4o-mini
L0L1_EMBEDDING_MODEL=text-embedding-3-small

# Database
DATABASE_URL=sqlite:///./l0l1.db
L0L1_VECTOR_DB_PATH=./data/vector

# Features
L0L1_ENABLE_PII_DETECTION=true
L0L1_ENABLE_LEARNING=true
L0L1_LEARNING_THRESHOLD=0.8

# Server
L0L1_API_HOST=0.0.0.0
L0L1_API_PORT=8000

# Background Tasks
REDIS_URL=redis://localhost:6379/0
```

## Per-Workspace Configuration

Workspaces can have their own configuration:

```python
from l0l1 import WorkspaceConfig

config = WorkspaceConfig(
    workspace_id="my-project",
    ai_provider="anthropic",
    enable_pii_detection=True,
    schema_path="./schemas/my-project.sql"
)
```

## Database Backend Configuration

### PostgreSQL
```bash
uv sync --extra postgres
DATABASE_URL=postgresql://user:pass@localhost:5432/l0l1
```

### MySQL
```bash
uv sync --extra mysql
DATABASE_URL=mysql://user:pass@localhost:3306/l0l1
```

### SQLite (Default)
```bash
DATABASE_URL=sqlite:///./l0l1.db
```
