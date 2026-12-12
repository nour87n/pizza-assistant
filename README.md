# Pizza Ordering Assistant — Batna

A Generative AI mini-project that helps customers ask questions about restaurant menus and place delivery orders through a conversational assistant.

The assistant supports **French, Algerian Darija (Arabizi and Arabic script), and mixed messages**.

The project covers three fictional pizzerias in Batna.

## 1. Main Features

- **LLM integration:** Understands customer messages and generates structured JSON actions.
- **Prompt Engineering:** Uses instructions and constraints to guide the AI.
- **RAG:** Retrieves relevant menu information to answer customer questions.
- **Multilingual support:** Handles French, Darija and Arabic.
- **Order Management:** Supports adding, removing and modifying pizzas.
- **Validation:** Checks menu items, quantities, sizes, ingredients and customer information.
- **Price Protection:** Prevents unsupported prices from being sent to customers.
- **Order Confirmation:** Generates a validated JSON ticket with an exact total.
- **Evaluation:** Tests answer accuracy, order correctness and invented prices.

**Main design principle:** The LLM understands the customer and proposes actions. Python validates orders, manages the basket, calculates prices and handles confirmation.

## 2. How It Works

```text
Customer Message
       |
       v
Language Detection
       |
       v
Menu Retrieval (RAG)
       |
       v
LLM Processing
       |
       v
JSON Action
       |
       v
Python Validation
       |
       v
Basket Update & Price Calculation
       |
       v
Order Recap & Confirmation
       |
       v
Validated Order Saved
```

The project includes two modes:

- **RAG:** Retrieves only relevant menu information.
- **Full Menu:** Sends the complete restaurant menus to the LLM.

Both modes are compared during evaluation.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main application logic |
| Groq / Llama | Language model inference |
| Sentence Transformers | Text embeddings |
| NumPy | Similarity calculations |
| Pydantic | Data and order validation |
| Gradio | Chat interface |
| Google Sheets | Optional order storage |

## 4. Project Structure

| File | Description |
|---|---|
| `app.py` | Gradio interface |
| `assistant.py` | Main assistant pipeline |
| `llm.py` | LLM API communication |
| `prompts.py` | AI instructions and JSON format |
| `retriever.py` | RAG and menu retrieval |
| `menus.py` | Restaurant menus and prices |
| `order.py` | Order management, validation and calculations |
| `normalize.py` | Darija text normalization |
| `i18n.py` | Language detection and translations |
| `evaluate.py` | Performance evaluation |
| `tests/` | Test cases and evaluation results |

## 5. Installation & Execution

Requirements: Python 3.10+

```bash
python -m venv .venv
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```ini
LLM_API_KEY=your_groq_api_key
LLM_MODEL=qwen/qwen3.8-27b
```

Run the application:

```bash
python app.py
```

## 6. Testing & Evaluation

Run the unit tests:

```bash
python tests/test_order.py
```

Run the evaluation:

```bash
python evaluate.py --mode both --k 6 --sleep 2
```

The evaluation uses a 30-case test set:

- 15 menu questions.
- 15 order conversations, including modifications.

The main evaluation metrics are:

- Answer accuracy.
- Exact order accuracy.
- Invented prices.
- Token usage and response time.

Results are available in `tests/results.json`.



## 7. AI Assistance

The project was developed with the assistance of AI tool (Claude ) Design decisions, code changes and results were reviewed by the student.