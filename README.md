

\# CCTV Surveillance Network Analysis



\## Project Title



Performance Analysis and Capacity Planning of IP CCTV

Surveillance Networks Using OMNeT++/INET



\## Overview



This project investigates the scalability, congestion,

network performance and reconstructed video quality of

wired IP CCTV surveillance networks.



The network consists of multiple CCTV cameras,

an Ethernet switch and a centralized recording server.



\## Technologies Used



\- OMNeT++ 6.0.3

\- INET Framework 4.5

\- C++

\- NED

\- Python

\- OpenCV

\- Pandas

\- NumPy

\- Matplotlib

\- Scikit-image



\## Research Gaps



1\. Integrated Network and Video Quality Analysis.

2\. Bitrate and Bandwidth-Aware Capacity Planning.



\## Project Features



\- Custom VideoCamera and VideoServer modules

\- UDP-based video fragment transmission

\- Camera scalability analysis

\- Throughput and packet loss analysis

\- End-to-end delay and jitter analysis

\- Bandwidth utilization

\- Queue length and queueing delay

\- Buffer overflow analysis

\- Synthetic video reconstruction

\- Frame loss and freezing analysis

\- PSNR and SSIM evaluation

\- Five-seed threshold validation

\- Bitrate and bandwidth comparison

\- Performance dashboards



\## Network Architecture



CCTV Cameras -> Ethernet Switch -> Recording Server



\- Camera access links: 100 Mbps

\- Server link: 100 Mbps or 1 Gbps

\- Switch buffer: 50 packets

\- Transport protocol: UDP

\- Packet payload: 1200 bytes

\- Simulation duration: 60 seconds



\## Experimental Setup



| Experiment | Runs analyzed |

|---|---:|

| Camera scalability | 6 |

| Threshold validation | 30 |

| Bitrate comparison | 3 |

| Bandwidth comparison | 1 |

| Total | 40 |



\## Key Findings



\- 23 cameras passed all five repetitions at

&#x20; 4 Mbps using a 100 Mbps Ethernet link.

\- Congestion appeared at 24 cameras.

\- Reducing bitrate to 2 Mbps enabled loss-free

&#x20; operation with 30 cameras in the tested run.

\- Upgrading the shared link to 1 Gbps enabled

&#x20; loss-free operation with 30 cameras at 4 Mbps

&#x20; in the tested run.



\## Final Results



| Bitrate | Link | Packet Loss | Frame Loss | SSIM |

|---|---|---:|---:|---:|

| 2 Mbps | 100 Mbps | 0% | 0% | 1.0000 |

| 4 Mbps | 100 Mbps | 21.00% | 43.33% | 0.5674 |

| 6 Mbps | 100 Mbps | 47.34% | 83.65% | 0.2007 |

| 4 Mbps | 1 Gbps | 0% | 0% | 1.0000 |



All four final comparison cases use 30 cameras.



\## Performance Dashboard



!\[Performance Dashboard](graphs/CCTV\_Complete\_Dashboard.png)



\## Threshold Validation



!\[Threshold Validation](graphs/threshold\_validation/Threshold\_Validation\_Dashboard.png)



\## Final Capacity Comparison



!\[Capacity Comparison](graphs/quick\_capacity/Quick\_Capacity\_Dashboard.png)



\## Python Dependencies



Install the required libraries:



&#x20;   pip install -r requirements.txt



\## Project Execution



Install OMNeT++ 6.0.3 and INET 4.5 separately.

Import the project into the OMNeT++ workspace,

configure INET as a referenced project and build

the custom C++ modules.



Run the required simulation configurations.



Generate the reference video using:



&#x20;   python video\_analysis/generate\_video.py



After generating the required simulation logs,

execute the analysis scripts.



\## Limitations



\- Synthetic playback reconstruction rather than

&#x20; actual compressed video transmission.

\- Fixed-rate UDP traffic.

\- Five seeds for threshold validation.

\- Single-seed final bitrate and bandwidth comparisons.

\- Raw packet logs and generated frame images are

&#x20; excluded from the repository and must be regenerated.



\## Team Members



Group 1 - Computer Networks Lab



\- Karima Kabir (Team Leader)

\- Umme Habiba Mahi

\- Ayesha Islam Sabrin

\- Afroza Sharmin Prome



\## Supervisor



Nourin Noushrat Noushin

Adjunct Lecturer

Department of Computer Science and Engineering



\## Institution



International Islamic University Chittagong (IIUC)



\## References



\[1] A. Varga and R. Hornig, An Overview of the

OMNeT++ Simulation Environment, SIMUTools, 2008.

https://doi.org/10.4108/ICST.SIMUTOOLS2008.3027



\[2] S. J. Y. Go, C. A. M. Festin and W. M. Tan,

An SDN-Based Framework for Improving the Performance

of Underprovisioned IP Video Surveillance Networks,

2019\.

https://doi.org/10.1016/j.jnca.2019.01.026



