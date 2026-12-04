package cctv_surveillance_analysis.simulations;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.ethernet.Eth1G;
import inet.node.ethernet.EthernetSwitch;
import inet.node.inet.StandardHost;

network CCTVBandwidthNetwork
{
    parameters:
        int numCameras = default(5);
        @display("bgb=950,500");
    submodules:
        configurator: Ipv4NetworkConfigurator { @display("p=80,45"); }
        switch: EthernetSwitch { @display("p=650,250"); }
        server: StandardHost { @display("p=860,250;i=device/server"); }
        camera[numCameras]: StandardHost { @display("p=65,125,m,8,68,85;i=device/pc"); }
    connections:
        for i=0..numCameras-1 {
            camera[i].ethg++ <--> Eth100M <--> switch.ethg++;
        }
        switch.ethg++ <--> Eth1G <--> server.ethg++;
}
