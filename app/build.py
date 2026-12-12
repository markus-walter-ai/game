import json
s=open('app-template.html').read()
img=open('img.json').read(); story=json.dumps(json.load(open('../tts/story.json')),ensure_ascii=False)
open('index.html','w').write(s.replace('__IMG__',img).replace('__STORY__',story))
