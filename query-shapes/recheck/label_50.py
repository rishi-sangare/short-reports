"""Labels from reading the 50 sampled wrong answers one by one (request, gold query, model answer).
The reader was an AI assistant (Claude), not a person. The script's label was visible in the file while reading, so the reading is not blind.
present = the asked operator is somewhere in the answer, right or wrong. missing = it is not. broken = the text is not a readable query and holds no operator."""
import json
PRESENT = {1,2,5,6,7,8,9,12,16,26,27,32,36,40,41,48}; BROKEN = {19,22}
rows = [json.loads(l) for l in open('../hand_check.jsonl')]
dis = 0
with open('../hand_check_labelled.jsonl','w') as f:
    for i,r in enumerate(rows,1):
        r['hand_label'] = 'present' if i in PRESENT else 'broken' if i in BROKEN else 'missing'
        r['reader'] = 'AI assistant, not blind to the script label'
        dis += (r['hand_label'] == 'present') == r['script_says_operator_missing']
        dis += (r['hand_label'] == 'broken') == r['valid']
        f.write(json.dumps(r)+'\n')
print(len(rows),'read; disagreements with the script:',dis)
from collections import Counter; print(Counter(r['hand_label'] for r in rows))
