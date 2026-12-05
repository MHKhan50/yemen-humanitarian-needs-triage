import argparse, json
from .agent import load_csv, prioritise, agent_brief

def main():
    p=argparse.ArgumentParser(prog="yemenrelief")
    p.add_argument("--input", default="data/sample_needs.csv")
    p.add_argument("--output", default="reports/priority_brief.json")
    args=p.parse_args()
    rows=prioritise(load_csv(args.input))
    brief=agent_brief(rows)
    import os
    os.makedirs("reports", exist_ok=True)
    with open(args.output,"w",encoding="utf-8") as f: json.dump({"ranked_needs":rows,"agent_brief":brief},f,indent=2)
    print(f"Wrote {args.output}")
    print(brief["summary"])
if __name__=="__main__": main()
