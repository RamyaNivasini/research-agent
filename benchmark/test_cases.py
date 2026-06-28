# benchmark/test_cases.py

TEST_CASES = [
    # Category 1: Factual Search (web_search required, no calculation)
    {
        "id": "F01",
        "category": "factual_search",
        "task": "What is the capital city of New Zealand?",
        "expected_keywords": ["wellington"],
        "requires_tools": ["web_search"],
        "difficulty": "easy"
    },
    {
        "id": "F02",
        "category": "factual_search",
        "task": "What programming language was created by Guido van Rossum?",
        "expected_keywords": ["python"],
        "requires_tools": [],
        "difficulty": "easy"
    },
    {
        "id": "F03",
        "category": "factual_search",
        "task": "Search the web to find the current version of the LangChain Python package.",
        "expected_keywords": ["langchain", "0.", "version"],
        "requires_tools": ["web_search"],
        "difficulty": "medium"
    },
    {
        "id": "F04",
        "category": "factual_search",
        "task": "Who developed the transformer architecture described in the paper 'Attention Is All You Need'?",
        "expected_keywords": ["vaswani", "google"],
        "requires_tools": [],
        "difficulty": "medium"
    },
    {
        "id": "F05",
        "category": "factual_search",
        "task": "Search the web to find what company developed the FAISS vector search library.",
        "expected_keywords": ["meta", "facebook"],
        "requires_tools": ["web_search"],
        "difficulty": "easy"
    },

    # Category 2: Calculation (execute_python required)
    {
        "id": "C01",
        "category": "calculation",
        "task": "Use code execution to calculate the compound interest on $10,000 invested at 7% annual rate for 10 years.",
        "expected_keywords": ["19671", "19672", "19673", "19674", "19675"],
        "requires_tools": ["execute_python"],
        "difficulty": "easy"
    },
    {
        "id": "C02",
        "category": "calculation",
        "task": "Use code execution to find all prime numbers between 50 and 100.",
        "expected_keywords": ["53", "59", "61", "67", "71", "73", "79", "83", "89", "97"],
        "requires_tools": ["execute_python"],
        "difficulty": "medium"
    },
    {
        "id": "C03",
        "category": "calculation",
        "task": "Use code execution to calculate the standard deviation of this list: [4, 8, 15, 16, 23, 42]",
        "expected_keywords": ["12", "13", "14"],
        "requires_tools": ["execute_python"],
        "difficulty": "medium"
    },
    {
        "id": "C04",
        "category": "calculation",
        "task": "Use code execution to calculate how many seconds are in a leap year.",
        "expected_keywords": ["31622400"],
        "requires_tools": ["execute_python"],
        "difficulty": "easy"
    },
    {
        "id": "C05",
        "category": "calculation",
        "task": "Use code execution to calculate the first 10 Fibonacci numbers.",
        "expected_keywords": ["0", "1", "1", "2", "3", "5", "8", "13", "21", "34"],
        "requires_tools": ["execute_python"],
        "difficulty": "easy"
    },

    # Category 3: Multi-step (both tools required in sequence)
    {
        "id": "M01",
        "category": "multi_step",
        "task": "Search the web to find what year PostgreSQL was first released. Then use code execution to calculate how many years ago that was.",
        "expected_keywords": ["1996", "1997", "29", "30"],
        "requires_tools": ["web_search", "execute_python"],
        "difficulty": "medium"
    },
    {
        "id": "M02",
        "category": "multi_step",
        "task": "Search the web to find the current population of Tokyo. Then use code to calculate what percentage of the world population (8.2 billion) that represents.",
        "expected_keywords": ["tokyo", "%", "percent"],
        "requires_tools": ["web_search", "execute_python"],
        "difficulty": "medium"
    },
    {
        "id": "M03",
        "category": "multi_step",
        "task": "Search the web to find what year the first iPhone was released. Then calculate how many days old someone born on that exact release date would be today.",
        "expected_keywords": ["2007", "days"],
        "requires_tools": ["web_search", "execute_python"],
        "difficulty": "hard"
    },
    {
        "id": "M04",
        "category": "multi_step",
        "task": "Search the web to find the speed of light in meters per second. Then use code to calculate how many kilometers light travels in one hour.",
        "expected_keywords": ["1079", "billion", "km"],
        "requires_tools": ["web_search", "execute_python"],
        "difficulty": "medium"
    },
    {
        "id": "M05",
        "category": "multi_step",
        "task": "Search the web to find the boiling point of water in Celsius. Then use code execution to convert it to Fahrenheit and Kelvin.",
        "expected_keywords": ["100", "212", "373"],
        "requires_tools": ["web_search", "execute_python"],
        "difficulty": "easy"
    },
]