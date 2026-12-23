"""Optional local Ollama call using metadata; never claims to have watched a video."""
import os
import requests


def suggest_original_idea(video):
    model=os.getenv('OLLAMA_MODEL','qwen3:4b')
    endpoint=os.getenv('OLLAMA_URL','http://localhost:11434/api/generate')
    instruction=(
        'You are a Vietnamese TikTok editor. Based ONLY on this public title and metadata, '
        'propose one ORIGINAL video idea inspired by the topic, not an edit of the source. '
        'Return in Vietnamese: 1) new 2-second hook; 2) 30-second scene outline; '
        '3) call-to-follow connected to a recurring series; 4) a checklist of footage '
        'the creator should shoot or legally license. No invented factual assertions. '
        'Do not suggest downloading or reposting the referenced video. '
        'Do not pretend to have watched the video.'
    )
    prompt=f'{instruction}\nSource title: {video["title"]}\nCategory: {video["topic"]}\nCreator: {video["channel_title"]}'
    r=requests.post(endpoint,json={'model':model,'prompt':prompt,'stream':False,
                                  'options':{'temperature':0.65}},timeout=180)
    r.raise_for_status()
    return r.json().get('response','No output')
