from pathlib import Path
from pipeline.acquire import read_participants

def main():
    path = Path(__file__).resolve().parents[1] / 'data' / 'raw' / 'sample_participants.csv'
    rows = read_participants(path)
    print(f'Acquire: {len(rows)} raw records read.')
    print('Starter only: remaining pipeline stages are not implemented.')

if __name__ == '__main__':
    main()
