<!-- Phase 10 爬取結果 -->
<!-- URL: https://medium.com/nethermind-eth/introducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015?source=rss----1bff9efe177b---4 -->
<!-- Type: filtered -->
<!-- Timestamp: 2025-09-11T11:11:34.009436 -->
<!-- Article ID: 2647 -->
<!-- Title: Introducing Monomer: The Cosmos SDK meets the OP Stack -->
<!-- Published: 2024-06-04 15:58:45 -->
<!-- Result: relevant -->
<!-- Confidence: high -->

---

# Introducing Monomer: The Cosmos SDK meets the OP Stack
[![Josh Klopfenstein](https://miro.medium.com/v2/resize:fill:32:32/1*dmbNkD5D-u45r44go_cf0g.png)](https://medium.com/@joshklop?source=post_page---byline--6c9ea09b3015---------------------------------------)
[Josh Klopfenstein](https://medium.com/@joshklop?source=post_page---byline--6c9ea09b3015---------------------------------------)
3 min read
·
Jun 4, 2024
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fvote%2Fnethermind-eth%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&user=Josh+Klopfenstein&userId=c7b9b1f030c0&source=---header_actions--6c9ea09b3015---------------------clap_footer------------------)
--
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fbookmark%2Fp%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&source=---header_actions--6c9ea09b3015---------------------bookmark_footer------------------)
Press enter or click to view image in full size
![](https://miro.medium.com/v2/resize:fit:700/1*0qxwdYNWMJPUQzMUQA36tw.png)
By 
## **TL;DR**
We’re excited to announce the release of **Monomer** , a joint development by 
## Advancing interoperability
Ethereum’s rollup-centric roadmap has led to the proliferation of blockchains at Layer 2. Most aim to achieve some level of Ethereum equivalence. While this may be sufficient for many use cases, application-specific blockchains enable developers to deliver vertically-integrated user experiences at lower costs.
The Cosmos SDK is a framework for building application-specific blockchains. Applications built using the Cosmos SDK are composed of _modules_ , many of which are available out-of-the box, allowing developers to easily build their own. For example, the widely-used 
By deploying a Cosmos SDK app on Ethereum, developers get the best of both worlds: direct access to Ethereum’s vast liquidity and user base, coupled with state-of-the-art app chain tooling in the Cosmos SDK.
## Deploying Cosmos SDK applications on the OP stack
The OP Stack is a set of independent components used to build rollups on Ethereum. Broadly speaking, the components are separated into consensus and execution layers. The consensus layer components control the execution layer’s fork choice via the Engine API.
From a user’s perspective, the execution layer is the interesting part. Many OP Stack rollups, such as Optimism and Base, use OP-Geth application as their execution layer. OP-Geth is a slightly modified version of go-ethereum, an Ethereum execution layer client.
Press enter or click to view image in full size
![](https://miro.medium.com/v2/resize:fit:700/1*vOqf1K3Br7RU_O3GEQsI4A.png)
Currently, most Cosmos SDK applications are deployed on top of CometBFT, an implementation of the Tendermint consensus algorithm. Unlike the OP Stack which uses the Engine API, CometBFT sends fork choice updates to the application using the Application BlockChain Interface (ABCI).
![](https://miro.medium.com/v2/resize:fit:505/1*1L6PdtcPREp5yhquczQ6SA.png)
Monomer allows us to take any Cosmos SDK application and deploy it as the execution layer on the OP stack.
> **It can be thought of as a translator between the consensus layer that speaks the Engine API and the execution layer that understands the ABCI.**
![](https://miro.medium.com/v2/resize:fit:666/1*fsQbHpsEOcZ4kSb9gbnKUw.png)
## Approaching production readiness
Monomer is designed to be simple and well-tested. We are rapidly working toward a production-ready release, which is aiming to support the 
The GitHub repository can be found 
## About Nethermind
We are a leading research and software engineering company developing tooling and infrastructure for blockchain ecosystems, specializing in Ethereum and Layer 2. With a focus on enhancing security, scalability, and stability, Nethermind drives innovation and adoption within the blockchain industry.
## About Polymer Labs
Polymer is building scalable on-chain networking for the verifiable internet. As an L2, Polymer leverages Ethereum as the source for truth for on-chain verification and coordination. Polymer is the first Layer 2 focused on enabling IBC interoperability, setting a new standard in blockchain technology. Polymer’s virtual IBC protocol enables it to act as the Network Layer providing IBC routing to connected L2s/3s.
