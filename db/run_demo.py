"""Create a fresh SQLite learning DB and run numbered queries. Standard library only."""
from pathlib import Path
import argparse
import sqlite3

BASE=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',default=':memory:',help='New DB path; default: in-memory')
    parser.add_argument('--query',type=int,choices=range(1,7),help='Run only Q1-Q6')
    args=parser.parse_args()
    if args.database!=':memory:' and Path(args.database).exists():
        parser.error('Choose a NEW database path; existing data will not be overwritten.')
    with sqlite3.connect(args.database) as db:
        db.executescript((BASE/'schema.sql').read_text(encoding='utf-8'))
        queries=[q.strip() for q in (BASE/'queries.sql').read_text(encoding='utf-8').split(';') if q.strip()]
        for i,query in enumerate(queries,1):
            if args.query and args.query!=i: continue
            cursor=db.execute(query)
            print(f'Q{i}: '+ ' | '.join(x[0] for x in cursor.description))
            for row in cursor: print(' | '.join(str(x) for x in row))

if __name__=='__main__': main()
