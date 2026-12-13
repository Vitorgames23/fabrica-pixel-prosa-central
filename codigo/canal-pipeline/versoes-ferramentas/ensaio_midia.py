#!/usr/bin/env python3
"""Renderiza mídia sintética e mede/decodifica o MP4, sem tocar em vídeos reais."""
import argparse,json,pathlib,subprocess,tempfile

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--candidato',required=True,type=pathlib.Path)
    a=p.parse_args()
    b=(a.candidato/'bin').resolve()
    ff,pr=[str(b/x) for x in ('ffmpeg','ffprobe')]
    with tempfile.TemporaryDirectory(prefix='pixel-midia-') as d:
        media=str(pathlib.Path(d)/'teste.mp4')
        subprocess.run([ff,'-v','error','-nostdin','-f','lavfi','-i','color=navy:s=320x180:r=24',
                        '-f','lavfi','-i','sine=frequency=440','-t','1','-c:v','libx264','-c:a','aac',media],check=True,timeout=25)
        r=json.loads(subprocess.check_output([pr,'-v','error','-show_entries','stream=codec_type,codec_name:format=duration','-of','json',media],timeout=10))
        expect={('video','h264'),('audio','aac')}
        got=[(s['codec_type'],s['codec_name']) for s in r['streams']]
        if len(got)!=2 or set(got)!=expect or abs(float(r['format']['duration'])-1.0)>0.08:
            raise SystemExit('RETIDO: formatos ou duração inesperados')
        subprocess.run([ff,'-v','error','-xerror','-i',media,'-f','null','-'],check=True,timeout=25)
        print('MP4 sintético: render, H.264/AAC, duração e decodificação OK.')
if __name__=='__main__': main()
