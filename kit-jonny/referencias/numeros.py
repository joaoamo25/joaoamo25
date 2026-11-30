"""Números de cada post do Instagram (views, alcance, salvos, compartilhamentos, retenção). Precisa de IG_ACCESS_TOKEN no ambiente."""
import json,os,subprocess
T=os.environ['IG_ACCESS_TOKEN'];B="https://graph.instagram.com/v23.0/"
g=lambda u: json.loads(subprocess.run(["curl","-gsS","--max-time","60",u],capture_output=True,text=True).stdout)
ms=g(B+"me/media?fields=id,caption,timestamp,permalink,media_product_type,like_count,comments_count&limit=60&access_token="+T)['data']
rows=[]
for m in ms:
    met="views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time" if m['media_product_type']=='REELS' else "views,reach,saved,shares,total_interactions,follows,profile_visits"
    d=g(B+m['id']+"/insights?metric="+met+"&access_token="+T)
    v={x['name']:x['values'][0]['value'] for x in d.get('data',[])}
    rows.append(dict(t=m['timestamp'][:10],sc=m['permalink'].split('/')[-2],tipo=m['media_product_type'],lk=m.get('like_count'),cm=m.get('comments_count'),cap=(m.get('caption') or '')[:55].replace('\n',' '),**v))
json.dump(rows,open('posts.json','w'),ensure_ascii=False)
for r in rows: print(r['t'],r['sc'],r['tipo'][:4],'views',r.get('views'),'reach',r.get('reach'),'lk',r['lk'],'cm',r['cm'],'sv',r.get('saved'),'sh',r.get('shares'),'wt',round((r.get('ig_reels_avg_watch_time') or 0)/1000,1),'|',r['cap'])
