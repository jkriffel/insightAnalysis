# Availability Analysis Project

This project is designed to analyze item sales and availability using Python and SQLite. It processes data from an Excel file and performs SQL queries to derive insights.

## Project Structure

```
availability-analysis
├── data
│   └── BV_Insight_Analysis.xlsx
├── src
│   ├── analysis.py
│   └── __init__.py
├── requirements.txt
└── README.md
```

## Files Description

- **data/BV_Insight_Analysis.xlsx**: Contains the data to be analyzed, specifically related to item sales and availability.
  
- **src/analysis.py**: The main analysis script that loads the data, cleans it, connects to an SQLite database, and performs SQL queries to analyze average sales and availability per item.
  
- **src/__init__.py**: Marks the `src` directory as a Python package. This file can be empty or contain package initialization code.
  
- **requirements.txt**: Lists the Python dependencies required for the project, such as `pandas` and `openpyxl`.

## Setup Instructions

1. Clone the repository or download the project files.
2. Navigate to the project directory.
3. Install the required dependencies using pip:

   ```
   pip install -r requirements.txt
   ```

4. Ensure that the `BV_Insight_Analysis.xlsx` file is located in the `data` directory.
5. Run the analysis script:

   ```
   python src/analysis.py
   ```

## Usage Examples

After running the script, the average sales and availability per item will be printed to the console. You can modify the SQL queries in `analysis.py` to explore different insights from the data.

## License

This project is licensed under the MIT License.