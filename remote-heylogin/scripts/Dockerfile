FROM mcr.microsoft.com/playwright:v1.62.1-noble@sha256:dcc5531e97840b9b5e794f2814476b21571c5124a3fca2267d73041f56e7580e
SHELL ["/bin/bash", "-eo", "pipefail", "-c"]
RUN curl -fsSL https://dl.google.com/linux/linux_signing_key.pub -o /usr/share/keyrings/google.asc && \
    gpg --show-keys --with-colons /usr/share/keyrings/google.asc | grep -q '^fpr:::::::::EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796:' && \
    echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/google.asc] https://dl.google.com/linux/chrome/deb/ stable main' >/etc/apt/sources.list.d/remote-chrome.list && \
    apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    google-chrome-stable x11vnc websockify novnc socat openbox xauth && \
    test -f /usr/share/novnc/core/rfb.js && google-chrome --version && \
    install -d -m 0700 -o pwuser -g pwuser /profile && rm -rf /var/lib/apt/lists/*
COPY --chmod=755 launch.sh /usr/local/bin/launch-browser
USER pwuser
ENV HOME=/home/pwuser DISPLAY=:79
WORKDIR /home/pwuser
ENTRYPOINT ["/usr/local/bin/launch-browser"]
