# Cutting Stock Problem – Column Generation Demo

A pedagogical web application demonstrating column generation for the Cutting Stock Problem using interactive visualization.

## Features

- Interactive input for stock length, product specifications, and demands
- Visualization of column generation iterations with dual prices
- Comparison between natural formulation and column generation approach
- Real-time pattern generation and cutting plan visualization
- Step-by-step iteration log showing algorithm progress

## Installation

```bash
git clone https://github.com/yourusername/cutting-stock-demo.git
cd cutting-stock-demo
pip install -r requirements.txt
```

## Usage

```bash
python app.py
```

Open your browser and navigate to `http://localhost:8080` to interact with the demo.

## What It Does

This tool teaches the column generation technique applied to the Cutting Stock Problem. Users define a problem instance (stock length, product lengths, and demands), and the application solves it using both a natural MIP formulation and column generation. The interface visualizes each iteration of the column generation algorithm, showing dual prices, reduced costs, and new patterns being added. This makes the algorithm's mechanics transparent and intuitive for students learning operations research.

## License

MIT License
