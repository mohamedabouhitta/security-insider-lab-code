# Lab 4, Task 2: container for the real-time cycle.
# Build the Task 1 image first (docker build -t xdp-lab4 ../task1): it has xdp-tools, tcpdump and the test tools.
FROM xdp-lab4
ENV DEBIAN_FRONTEND=noninteractive

# Java 8 for the flowmeter (CICFlowMeter, as in Lab 2) and Python for the classifier
RUN apt-get update && apt-get install -y --no-install-recommends \
    openjdk-8-jdk-headless python3-venv curl \
    && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
ENV PATH=$JAVA_HOME/bin:$PATH

# flowmeter: same source as in Lab 2; jnetpcap is not on Maven Central, so its bundled jar goes into the local repo
WORKDIR /opt
RUN git clone https://github.com/ahlashkari/CICFlowMeter.git cfm && git -C cfm checkout 98a5eba
WORKDIR /opt/cfm
RUN d=/root/.m2/repository/org/jnetpcap/jnetpcap/1.4.1 && mkdir -p $d \
 && cp jnetpcap/linux/jnetpcap-1.4.r1425/jnetpcap.jar $d/jnetpcap-1.4.1.jar \
 && printf '<project><modelVersion>4.0.0</modelVersion><groupId>org.jnetpcap</groupId><artifactId>jnetpcap</artifactId><version>1.4.1</version></project>' > $d/jnetpcap-1.4.1.pom
RUN chmod +x gradlew && ./gradlew --no-daemon installDist

# classifier: the same library versions that trained the model in Lab 3
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir pandas==3.1.1 scikit-learn==1.9.1 joblib==1.6.0 numpy==2.5.5
ENV PATH=/opt/venv/bin:$PATH
WORKDIR /work
