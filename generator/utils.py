import os

def is_running_in_docker():
    if os.path.exists('/.dockerenv'):
        return True

    try:
        with open('/proc/1/cgroup', 'rt') as f:
            content = f.read()
            return 'docker' in content or 'containerd' in content
    except Exception:
        return False