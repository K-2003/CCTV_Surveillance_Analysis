
package cctv_surveillance_analysis.simulations;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.ethernet.EthernetSwitch;
import inet.node.inet.StandardHost;
network CCTVNetwork
{
    parameters:
        int numCameras = default(5);

        @display("bgb=1000,650");

    submodules:

        configurator: Ipv4NetworkConfigurator {
            @display("p=100,50");
        }

        switch: EthernetSwitch {
            @display("p=550,320;i=device/switch");
        }

        server: StandardHost {
            @display("p=850,320;i=device/server");
        }

        camera[numCameras]: StandardHost {
            @display("p=80,130,m,5,80,85;i=device/pc");
        }

    connections:

        for i=0..numCameras-1 {

            camera[i].ethg++ <--> Eth100M
                <--> switch.ethg++;
        }

        switch.ethg++ <--> Eth100M
            <--> server.ethg++;
}
