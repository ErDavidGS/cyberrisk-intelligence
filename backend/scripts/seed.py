import argparse
import os
from app.core.database import SessionLocal
from app.services.seed import seed

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--email',default=os.getenv('SEED_ADMIN_EMAIL','admin@example.test'))
    parser.add_argument('--examples',action='store_true',help='Add 3 clearly marked internal asset examples')
    args=parser.parse_args()
    passwd=os.getenv('SEED_ADMIN_PASSWORD','')
    if len(passwd)<12:
        raise SystemExit('Set SEED_ADMIN_PASSWORD in .env (minimum 12 characters)')
    with SessionLocal() as db:
        print(seed(db,args.email,passwd,args.examples))
    print('Created/kept admin account',args.email)
if __name__=='__main__': main()
