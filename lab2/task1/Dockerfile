FROM eclipse-temurin:8-jdk
RUN apt-get update && apt-get install -y --no-install-recommends git libpcap0.8 libpcap-dev && rm -rf /var/lib/apt/lists/*
# CICFlowMeter, pinned to the commit we used
RUN git clone https://github.com/ahlashkari/CICFlowMeter.git /cfm && git -C /cfm checkout 98a5eba
WORKDIR /cfm
# jnetpcap is not on Maven Central: install the bundled jar into the local repo (what the README does with mvn)
RUN d=/root/.m2/repository/org/jnetpcap/jnetpcap/1.4.1 && mkdir -p $d \
 && cp jnetpcap/linux/jnetpcap-1.4.r1425/jnetpcap.jar $d/jnetpcap-1.4.1.jar \
 && printf '<project><modelVersion>4.0.0</modelVersion><groupId>org.jnetpcap</groupId><artifactId>jnetpcap</artifactId><version>1.4.1</version></project>' > $d/jnetpcap-1.4.1.pom
RUN chmod +x gradlew && ./gradlew --no-daemon installDist
