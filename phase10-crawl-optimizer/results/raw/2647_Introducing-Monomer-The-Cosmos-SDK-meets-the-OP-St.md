<!-- Phase 10 爬取結果 -->
<!-- URL: https://medium.com/nethermind-eth/introducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015?source=rss----1bff9efe177b---4 -->
<!-- Type: raw -->
<!-- Timestamp: 2025-09-11T11:11:31.467571 -->
<!-- Article ID: 2647 -->
<!-- Title: Introducing Monomer: The Cosmos SDK meets the OP Stack -->
<!-- Published: 2024-06-04 15:58:45 -->
<!-- Result: relevant -->
<!-- Confidence: high -->

---

[Sitemap](https://medium.com/sitemap/sitemap.xml)
[Open in app](https://rsci.app.link/?%24canonical_url=https%3A%2F%2Fmedium.com%2Fp%2F6c9ea09b3015&%7Efeature=LoOpenInAppButton&%7Echannel=ShowPostUnderCollection&%7Estage=mobileNavBar&source=post_page---top_nav_layout_nav-----------------------------------------)
Sign up
[Sign in](https://medium.com/m/signin?operation=login&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&source=post_page---top_nav_layout_nav-----------------------global_nav------------------)
[Medium Logo](https://medium.com/?source=post_page---top_nav_layout_nav-----------------------------------------)
[Write](https://medium.com/m/signin?operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnew-story&source=---top_nav_layout_nav-----------------------new_post_topnav------------------)
[](https://medium.com/search?source=post_page---top_nav_layout_nav-----------------------------------------)
Sign up
[Sign in](https://medium.com/m/signin?operation=login&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&source=post_page---top_nav_layout_nav-----------------------global_nav------------------)
![](https://miro.medium.com/v2/resize:fill:32:32/1*dmbNkD5D-u45r44go_cf0g.png)
## [Nethermind.eth](https://medium.com/nethermind-eth?source=post_page---publication_nav-1bff9efe177b-6c9ea09b3015---------------------------------------)
·
[Follow publication](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fsubscribe%2Fcollection%2Fnethermind-eth&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&collection=Nethermind.eth&collectionId=1bff9efe177b&source=post_page---publication_nav-1bff9efe177b-6c9ea09b3015---------------------publication_nav------------------)
[![Nethermind.eth](https://miro.medium.com/v2/resize:fill:38:38/1*kTFa8altag1umEG1Y4C2NA.png)](https://medium.com/nethermind-eth?source=post_page---post_publication_sidebar-1bff9efe177b-6c9ea09b3015---------------------------------------)
Nethermind is a blockchain research and software engineering company. We share technical tutorials and informative posts on #ethereum, #layer2 solutions, #StarkNet, #DeFi and #Web3
[Follow publication](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fsubscribe%2Fcollection%2Fnethermind-eth&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&collection=Nethermind.eth&collectionId=1bff9efe177b&source=post_page---post_publication_sidebar-1bff9efe177b-6c9ea09b3015---------------------post_publication_sidebar------------------)
# Introducing Monomer: The Cosmos SDK meets the OP Stack
[![Josh Klopfenstein](https://miro.medium.com/v2/resize:fill:32:32/1*dmbNkD5D-u45r44go_cf0g.png)](https://medium.com/@joshklop?source=post_page---byline--6c9ea09b3015---------------------------------------)
[Josh Klopfenstein](https://medium.com/@joshklop?source=post_page---byline--6c9ea09b3015---------------------------------------)
3 min read
·
Jun 4, 2024
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fvote%2Fnethermind-eth%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&user=Josh+Klopfenstein&userId=c7b9b1f030c0&source=---header_actions--6c9ea09b3015---------------------clap_footer------------------)
--
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fbookmark%2Fp%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&source=---header_actions--6c9ea09b3015---------------------bookmark_footer------------------)
Listen
Share
Press enter or click to view image in full size
![](https://miro.medium.com/v2/resize:fit:700/1*0qxwdYNWMJPUQzMUQA36tw.png)
By [Colin Kennedy](https://www.linkedin.com/in/colin-kennedy-b98ab071/) and [Josh Klopfenstein](https://twitter.com/joshklop).
## **TL;DR**
We’re excited to announce the release of **Monomer** , a joint development by [**Nethermind**](https://www.nethermind.io/) and [**Polymer Labs**](https://www.polymerlabs.org/). Monomer serves as a compatibility layer allowing Cosmos SDK applications to be deployed as Ethereum rollups on the OP Stack.
## Advancing interoperability
Ethereum’s rollup-centric roadmap has led to the proliferation of blockchains at Layer 2. Most aim to achieve some level of Ethereum equivalence. While this may be sufficient for many use cases, application-specific blockchains enable developers to deliver vertically-integrated user experiences at lower costs.
The Cosmos SDK is a framework for building application-specific blockchains. Applications built using the Cosmos SDK are composed of _modules_ , many of which are available out-of-the box, allowing developers to easily build their own. For example, the widely-used [IBC](https://tutorials.cosmos.network/academy/3-ibc/1-what-is-ibc.html) (Inter-Blockchain Communication) modules facilitate trust-minimized bridging.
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
Monomer is designed to be simple and well-tested. We are rapidly working toward a production-ready release, which is aiming to support the [Polymer](https://www.polymerlabs.org/) chain as its first rollup.
The GitHub repository can be found [**here**](https://github.com/polymerdao/monomer). Get in touch with us [**here**](https://forms.gle/JcN78KHoubVYuuAt5)
## About Nethermind
We are a leading research and software engineering company developing tooling and infrastructure for blockchain ecosystems, specializing in Ethereum and Layer 2. With a focus on enhancing security, scalability, and stability, Nethermind drives innovation and adoption within the blockchain industry.
[_www.nethermind.io_](https://www.nethermind.io/)
## About Polymer Labs
Polymer is building scalable on-chain networking for the verifiable internet. As an L2, Polymer leverages Ethereum as the source for truth for on-chain verification and coordination. Polymer is the first Layer 2 focused on enabling IBC interoperability, setting a new standard in blockchain technology. Polymer’s virtual IBC protocol enables it to act as the Network Layer providing IBC routing to connected L2s/3s.
[Cosmos Network](https://medium.com/tag/cosmos-network?source=post_page-----6c9ea09b3015---------------------------------------)
[Op Stack](https://medium.com/tag/op-stack?source=post_page-----6c9ea09b3015---------------------------------------)
[Ethereum](https://medium.com/tag/ethereum?source=post_page-----6c9ea09b3015---------------------------------------)
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fvote%2Fnethermind-eth%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&user=Josh+Klopfenstein&userId=c7b9b1f030c0&source=---footer_actions--6c9ea09b3015---------------------clap_footer------------------)
--
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fvote%2Fnethermind-eth%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&user=Josh+Klopfenstein&userId=c7b9b1f030c0&source=---footer_actions--6c9ea09b3015---------------------clap_footer------------------)
--
[](https://medium.com/m/signin?actionUrl=https%3A%2F%2Fmedium.com%2F_%2Fbookmark%2Fp%2F6c9ea09b3015&operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&source=---footer_actions--6c9ea09b3015---------------------bookmark_footer------------------)
[![Nethermind.eth](https://miro.medium.com/v2/resize:fill:48:48/1*kTFa8altag1umEG1Y4C2NA.png)](https://medium.com/nethermind-eth?source=post_page---post_publication_info--6c9ea09b3015---------------------------------------)
[![Nethermind.eth](https://miro.medium.com/v2/resize:fill:64:64/1*kTFa8altag1umEG1Y4C2NA.png)](https://medium.com/nethermind-eth?source=post_page---post_publication_info--6c9ea09b3015---------------------------------------)
## [Published in Nethermind.eth](https://medium.com/nethermind-eth?source=post_page---post_publication_info--6c9ea09b3015---------------------------------------)
[496 followers](https://medium.com/nethermind-eth/followers?source=post_page---post_publication_info--6c9ea09b3015---------------------------------------)
·[Last published Jul 31, 2024](https://medium.com/nethermind-eth/rpgf-retrospective-building-op-nethermind-c9c35bea1a5d?source=post_page---post_publication_info--6c9ea09b3015---------------------------------------)
Nethermind is a blockchain research and software engineering company. We share technical tutorials and informative posts on #ethereum, #layer2 solutions, #StarkNet, #DeFi and #Web3
[![Josh Klopfenstein](https://miro.medium.com/v2/resize:fill:48:48/1*dmbNkD5D-u45r44go_cf0g.png)](https://medium.com/@joshklop?source=post_page---post_author_info--6c9ea09b3015---------------------------------------)
[![Josh Klopfenstein](https://miro.medium.com/v2/resize:fill:64:64/1*dmbNkD5D-u45r44go_cf0g.png)](https://medium.com/@joshklop?source=post_page---post_author_info--6c9ea09b3015---------------------------------------)
## [Written by Josh Klopfenstein](https://medium.com/@joshklop?source=post_page---post_author_info--6c9ea09b3015---------------------------------------)
[1 follower](https://medium.com/@joshklop/followers?source=post_page---post_author_info--6c9ea09b3015---------------------------------------)
·[1 following](https://medium.com/@joshklop/following?source=post_page---post_author_info--6c9ea09b3015---------------------------------------)
## No responses yet
[](https://policy.medium.com/medium-rules-30e5502c4eb4?source=post_page---post_responses--6c9ea09b3015---------------------------------------)
![](https://miro.medium.com/v2/resize:fill:32:32/1*dmbNkD5D-u45r44go_cf0g.png)
Write a response
[What are your thoughts?](https://medium.com/m/signin?operation=register&redirect=https%3A%2F%2Fmedium.com%2Fnethermind-eth%2Fintroducing-monomer-the-cosmos-sdk-meets-the-op-stack-6c9ea09b3015&source=---post_responses--6c9ea09b3015---------------------respond_sidebar------------------)
Cancel
Respond
[Help](https://help.medium.com/hc/en-us?source=post_page-----6c9ea09b3015---------------------------------------)
[Status](https://status.medium.com/?source=post_page-----6c9ea09b3015---------------------------------------)
[About](https://medium.com/about?autoplay=1&source=post_page-----6c9ea09b3015---------------------------------------)
[Careers](https://medium.com/jobs-at-medium/work-at-medium-959d1a85284e?source=post_page-----6c9ea09b3015---------------------------------------)
Press
[Blog](https://blog.medium.com/?source=post_page-----6c9ea09b3015---------------------------------------)
[Privacy](https://policy.medium.com/medium-privacy-policy-f03bf92035c9?source=post_page-----6c9ea09b3015---------------------------------------)
[Rules](https://policy.medium.com/medium-rules-30e5502c4eb4?source=post_page-----6c9ea09b3015---------------------------------------)
[Terms](https://policy.medium.com/medium-terms-of-service-9db0094a1e0f?source=post_page-----6c9ea09b3015---------------------------------------)
[Text to speech](https://speechify.com/medium?source=post_page-----6c9ea09b3015---------------------------------------)
