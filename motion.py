from pathlib import Path
import subprocess as sp
import corners

def compose(base,tiles,shape):
    result=base.with_suffix('.mp4')
    theme=tiles[0][0].parent.name
    grade={
        'flexoki-light':'hue=s=0,eq=contrast=0.95:brightness=0.02,colorchannelmixer=rr=1:rg=0:rb=0:gr=0:gg=0.950:gb=0:br=0:bg=0:bb=0.820',
        'vantablack':'hue=s=0,eq=contrast=1.10:brightness=-0.055',
        'white':'hue=s=0,eq=brightness=0.06',
        'hackerman':'hue=s=0,colorbalance=gm=0.19:gh=0.1:rm=-0.10:bm=-0.05',
        'matte-black':'eq=saturation=0.24:brightness=-0.09',
        'solitude':'eq=saturation=0.35:brightness=-0.04',
        'lupine':'colorbalance=bm=0.13:rm=-0.07',
        'catppuccin':'colorbalance=bm=0.10:rm=0.05:gm=-0.04',
        'miasma':'colorbalance=gm=0.06:bm=-0.08,eq=saturation=0.65:brightness=-0.05',
        'tokyo-night':'colorbalance=bm=0.09:rm=-0.04,eq=brightness=-0.055',
        'vice-afterglow':'colorbalance=rm=0.12:bm=0.06:gm=-0.04',
        'rose-pine':'colorbalance=rm=0.09:bm=0.04,eq=saturation=0.72',
        'mong-kok-neon-rain':'colorbalance=rm=0.06:bm=0.06,eq=brightness=-0.06',
    }.get(theme,'eq=saturation=0.78:brightness=-0.025')
    args=['ffmpeg','-nostdin','-v','error','-y','-framerate','24','-i',str(base)]
    loop='loop=loop=119:size=1:start=0,setpts=N/(24*TB)'
    filters=[f'[0:v]format=yuv420p,{loop}[base0]']
    for n,(clip,box) in enumerate(tiles):
        x,y,w,h=[2*v for v in box]
        mask=base.with_name(f'tile-mask-{n}.png')
        sp.run(['magick','-size',f'{w}x{h}','xc:white',*corners.mask(w,h,*shape),
                '-alpha','extract','-depth','8',str(mask)],check=True)
        args+=['-threads','2','-i',str(clip),'-framerate','24','-i',str(mask)]
        filters.extend([
            f'[{2*n+1}:v]scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},{grade},format=yuv420p[film{n}]',
            f'[{2*n+2}:v]format=gray,{loop}[mask{n}]',
            f'[film{n}][mask{n}]alphamerge[tile{n}]',
            f'[base{n}][tile{n}]overlay={x}:{y}:shortest=1:format=yuv420[base{n+1}]'])
    sp.run(args+['-filter_complex_threads','3','-filter_complex',';'.join(filters),
            '-map',f'[base{len(tiles)}]','-frames:v','120','-an','-c:v','libx264','-threads','6',
            '-preset','veryfast','-crf','16','-pix_fmt','yuv420p',str(result)],check=True,timeout=65)
    return result
