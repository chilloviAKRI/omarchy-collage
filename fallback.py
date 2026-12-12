from pathlib import Path
import fcntl,os,subprocess as sp,time

home=Path.home()
state=home/'.local/share/omarchy-collage/state'
link=home/'.local/state/omarchy/current/background'
theme_file=link.parent/'theme.name'
folders=home/'.config/omarchy/backgrounds'
runtime=Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))
marker=state/'paused-video'

def online():
    return (runtime/'owe/owed.sock').exists() and sp.run(
        ['systemctl','--user','is-active','--quiet','owed.service']).returncode==0

def preview(video):
    image=video.with_suffix('.png')
    if not image.exists() or image.stat().st_mtime_ns<=video.stat().st_mtime_ns:
        tmp=state/'preview-tmp.png'
        sp.run(['ffmpeg','-nostdin','-v','error','-y','-hwaccel','none','-threads','2',
                '-i',video,'-frames:v','1','-threads','2','-compression_level','2',tmp],
               check=True,timeout=15)
        tmp.replace(image)
    return image

def paused():
    if not marker.is_file():return None
    video=Path(marker.read_text())
    if video.exists() and video.parent==folders/theme_file.read_text().strip() and link.resolve()==video.with_suffix('.png'):
        return video
    marker.unlink(missing_ok=True)
    return None

def freeze():
    video=link.resolve()
    if video.parent!=folders/theme_file.read_text().strip() or video.name not in ('collage-0.mp4','collage-1.mp4') or not video.is_file():
        return
    image=preview(video)
    with (runtime/'omarchy-theme-set.lock').open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX)
        if link.resolve()!=video:return
        marker.write_text(str(video))
        temp=link.with_name('background.collage-tmp')
        temp.unlink(missing_ok=True)
        temp.symlink_to(image)
        temp.replace(link)
        sp.run(['omarchy-shell','-q','background','setInstant',image],timeout=5,check=True)
    print('Static collage',image)

def resume():
    video=paused()
    if not video:return
    for _ in range(40):
        if (runtime/'owe/owed.sock').exists():
            with (runtime/'omarchy-theme-set.lock').open('a') as guard:
                fcntl.flock(guard,fcntl.LOCK_EX)
                if paused()!=video:return
                if sp.run(['owe','set',video],timeout=5).returncode==0 and link.resolve()==video:
                    marker.unlink(missing_ok=True)
                    print('Animated collage',video)
                    return
        time.sleep(.1)
    raise RuntimeError('OWE is not ready, keeping the static frame')

if __name__=='__main__':
    import sys
    with (state/'lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if sys.argv[1]=='stop':
            if not online():freeze()
        else:resume()
