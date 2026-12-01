import json,sys,base64
img,prompt,out=sys.argv[1],sys.argv[2],sys.argv[3]
b=base64.b64encode(open(img,'rb').read()).decode()
json.dump({"model":"gemini-omni-1.2-flash","input":[{"type":"text","text":prompt},{"type":"image","data":b,"mime_type":"image/jpeg"}],"generation_config":{"video_config":{"task":"image_to_video"}}},open(out,'w'))
