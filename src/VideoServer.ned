
package cctv_surveillance_analysis;

import inet.applications.udpapp.UdpSink;

simple VideoServer extends UdpSink
{
    parameters:

        @class(cctv::VideoServer);

        @display("i=block/sink");

        string logDirectory =
            default("results/video_logs");

        localPort = default(5000);

        startTime = default(0s);

        stopTime = default(-1s);
}
