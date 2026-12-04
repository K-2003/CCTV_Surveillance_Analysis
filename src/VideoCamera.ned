
package cctv_surveillance_analysis;

import inet.applications.udpapp.UdpBasicApp;

simple VideoCamera extends UdpBasicApp
{
    parameters:

        @class(cctv::VideoCamera);

        @display("i=device/pc");

        // Video configuration
        int fragmentsPerFrame = default(20);

        // Directory for transmission logs
        string logDirectory =
            default("results/video_logs");

        // Network configuration
        messageLength = default(1200B);

        sendInterval = default(2.4ms);

        startTime = default(1s);

        stopTime = default(55s);

        destAddresses = default("server");

        destPort = default(5000);

        dontFragment = default(true);
}
