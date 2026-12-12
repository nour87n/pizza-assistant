
# Pizza Ordering Assistant – Batna

A multilingual AI assistant that answers questions about pizza menus and helps customers place delivery orders for three fictional pizzerias in Batna.

The assistant supports French, Algerian Darija (Arabizi and Arabic script), and mixed languages.

## Installation and launch (4 commands)

```bash
git clone https://github.com/nour87n/pizzaassistant.git && cd pizzaassistant
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
python app.py
```

Before the last command, open the file `.env` and paste your own key:

```
LLM_API_KEY=gsk_your_key_here
LLM_MODEL=llama-3.3-70b-versatile
```

Then open **http://127.0.0.1:7860** in your browser.
(`LLM_MODEL` can be any chat model available on your Groq account, for example
`openai/gpt-oss-120b`. Check the exact names in the Groq console.)

## 1. Project Idea

The project combines an LLM with Python to provide a reliable pizza ordering experience.

- **LLM:** Understands customer messages and generates actions in JSON format.
- **Python:** Validates actions, manages orders, calculates prices, and handles confirmations.

The LLM does not calculate prices or confirm orders. These tasks are handled by Python to ensure accuracy.

## 2. Main Features

- **LLM Integration:** Uses Groq API to process customer requests.
- **Prompt Engineering:** Guides the model using clear instructions and rules.
- **RAG:** Retrieves relevant information from restaurant menus.
- **Structured Output:** The model generates JSON actions that Python validates.
- **Order Management:** Customers can add, remove, or modify items.
- **Multilingual Support:** French, Darija, and Arabic.
- **Order Validation:** Checks products, quantities, phone numbers, and delivery zones.
- **Price Accuracy:** Python calculates all prices and totals.
- **Model Comparison:** Compares two Groq models using the same questions.
- **Evaluation:** Measures accuracy, response time, token usage, and order correctness.

## 3. How Does It Work?

1. The customer sends a message.
2. RAG retrieves relevant menu information.
3. The LLM understands the request and generates a JSON action.
4. Python validates the action and updates the order.
5. Python calculates prices and checks whether information is missing.
6. The assistant responds to the customer or confirms the order.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Groq API | LLM integration |
| Sentence Transformers | Embeddings for RAG |
| NumPy | Similarity calculations |
| Pydantic | Data and order validation |
| Gradio | User interface |

## 5. Models

The project uses two Groq models for comparison:

- **Main Model:** `qwen/qwen3.8-27b`
- **Comparison Model:** `openai/gpt-oss-120b`

Both models are evaluated using the same questions and conditions to compare their performance.

## 6. Evaluation

The project uses a test set of 30 cases:

- 15 menu-related questions.
- 15 ordering conversations.

The evaluation measures:

- Answer accuracy.
- Order correctness.
- Incorrect or invented prices.
- Response time.
- Token usage.

It also compares two approaches:

- **RAG Mode:** Sends only relevant menu information to the model.
- **Full Menu Mode:** Sends the complete restaurant menus.

## 7. Generative AI Concepts Demonstrated

- LLM Integration
- Prompt Engineering
- Retrieval-Augmented Generation (RAG)
- Embeddings and Similarity Search
- Structured JSON Output
- Data Validation with Python
- Model Evaluation and Comparison

## 8. Main Design Principle

The main idea behind this project is:

**The LLM understands the customer, but Python controls the order.**

This separation makes the application more reliable and prevents the model from inventing products, prices, or order totals.

## 9. AI Assistance Disclosure

AI tools (Claude , chatGPT) were used as assistants during the development of this project to help with code explanations, debugging, troubleshooting, and improving documentation. The project implementation, testing, evaluation, and final decisions were reviewed and validated by the student.