# BMSSP

본 레포지토리는 논문 [Breaking the Sorting Barrier for Directed Single-Source Shortest Paths](https://arxiv.org/pdf/2504.17033)의 BMSSP 알고리즘의 구현체이다.

해당 논문이 주장하는 Path finding 알고리즘은 기존에 최적이라 여겨지며 사용되던 Dijkstra의 O(n log n) 시간복잡도 보다 효율적인 O(n log<sup>2/3</sup> n)을 지니며, 이전의 보다 효율적이었던 다른 알고리즘들과 달리 무작위성을 지니지 않으며 Dijktra와 동일한 제약(non-negative edges)을 지니며 결정론적인 최초의 알고리즘이다. 

증명은 생략하며, 더 자세한 설명은 논문을 읽어보길 바란다. 이하는 Section 3의 알고리즘의 구현에 필요한 이해다.

---

$$
k=\left\lfloor \log^{1/3}n \right\rfloor,
t=\left\lfloor \log^{2/3}n \right\rfloor
$$

### 전체 흐름
1. 분할 정복의 골격
- 정점 집합 U를 약 2<sup>t</sup>개의 조각으로 거리순 대략 정렬되게 나누고(완전 정렬 아님), 각 조각을 더 작게 쪼개며 재귀한다. 이를 통해 대략 (log n) / t 레벨 안에 단일 정점까지 줄어든다. 각 단계에서는 "가장 가까운 정점들 묶음"만 확정하고 "우리가 실제로 어디까지 진척됐는지"를 경계값(boundary) B'로 보고한다.
2. Frontier S와 부분문제 BMSSP
- 현재까지 d(u) < b인 정점은 모두 complete이고 그들로부터 나가는 간선은 모두 완화했다고 하자. 이제 아직 incomplete인 정점들 가운데 추정 거리가 b ≤ d^[v] < B 인 것들의 집합을 Frontier S라 두고(미정렬 상태), "S에서 시작해서 B 미만 거리까지만 최단경로를 전파" 하는 부분 문제를 BMSSP(l, B, S)라고 부른다. 이 서브루틴이 경계를 한 칸 혹은 여러 칸 전진 시키는 일을 한다. 
3. BMSSP의 계약(레벨 l에서)
- BMSSP는 시간 O((kl + tl / k + t)|U|) 안에,
    - 새로운 경계 B' ≤ B와,
    - d(v) < B'이고 최단경로가 S를 지난 정점들의 집합 U(반복 끝에 U는 전부 complete)를 돌려준다.
- 또한 2가지 경우 중 하나로 끝난다.
    - 성공 실행: B' \ B(요청한 경계를 끝까지 밀어붙임)
    - 부분 실행: 작업량이 커서 중간에 stop, 이때 |U| = Θ(k⋅2<sup>lt</sup>) 수준까지 확정해둔다.
- 최상위 레벨에서는 
$
l = \left\lceil \log n/t \right\rceil, 
S = {s},
B=\infty 
$
로 한번만 BMSSP를 부르면 된다. 이때는 |U| ≤ |V| = o(kn)이기 때문에 반드시 성공 실행이 되며 전체 최단거리들이 계산된다. 선택한 k, t로 전체 시간은 O(m log<sup>2/3</sup>n).

---

### BMSSP 구현: 단계별(레벨 l)
#### A. 기저 단계 l = 0 -> "미니 다익스트라"
- S = {x}가 하나이고 x는 complete
- x에서 시작해 B 미만 거리에서 최단 경로가 x를 경유하는 정점들을 최대 k + 1개까지 힙으로 탐색한다
- k + 1개를 못 찾으면 B' <- B, U <- 찾은 집합;
- k + 1개를 찾으면 B' <- $B'\gets max_{v\in U_{0}}d(u), U\gets \left\{ v\in U_{0} : d(v)< B' \right\}$ 로 경계를 끊어 보고한다.
    - Remark 3.4: 간선 완화 조건을 $\hat{d}[u]+w_{uv}\le \hat{d}[v]$ 로 두는 것이 포인트이다. 하위 레벨에서 완화한 간선을 상위 레벨에서 재사용하려면 등호가 필요하다.
#### B. 상위 단계 l > 0 -> "축소 & 재귀 & 배치삽입"
1. FindPivots(B,S) 호출(Lemma 3.2)
- 아이디어: BF식 완화 k번만 전역으로 수행해본다.
    - 이때 b ≤ d(⋅) < B 구간에서 최단경로가 해당 구간 정점을 k개 이하만 거치면 그 정점은 이미 complete 된다. 
    - 반대로, k개 이상을 거치는 큰 shortest-path tree의 루트(=S의 정점)만 재귀에 넘기면 충분하다. 이 루트 노드들이 pivot이 된다.
- 결과: 
    - W: 이번 단계에서 complete로 보낼 정점들의 모음(크기 O(k|S)).
    - P ⊆ S: 재귀에 정말 필요한 pivot 집합으로 $\left| P \right|\le \left| W \right|/k\le \left| \tilde{U} \right|/k$.
- 비용: $O(\min\left\{ k^{2}\left| S \right|, k\left| \tilde{U} \right| \right\})$
2. 부분 정렬 힙 구조 D 준비(Lemma 3.3)
- 매 레벨에서 다음 재귀에 보낼 키(정점)들을 조금만(≤M := 2<sup>(l-1)t</sup>) 뽑아 쓰기 위해 부분 정렬 자료구조를 사용한다.
- 지원 연산:
    - Insert: O(max{1,log(N/M)})
    - Batch Prepend: 현재 모든 값보다 더 작은 값들 묶음을 한 번에 밀어넣는다. O(L max{1, log(L/M)})
    - Pull: 가장 작은 값의 키들을 |S'| ≤ M개 + 나머지를 가르는 하한 x를 O(|S'|)에 뽑음
- 내부는 블록 기반 연결리스트 + Red-black Tree로 상한 유지.
3.  초기화
- P의 각 정점 x를 키로 $\left\langle x,\hat{d}[x] \right\rangle$ 를 D에 넣고,  $B'_{0} \gets \text{min}_{x \in P}\hat{d}[x],U\gets\emptyset$. 이후 여러 phase를 반복한다.
4. 반복(i번째 phase)
    1. pull: D에서 가장 작은 값들 중 최대 M개를 뽑아 S<sub>i</sub>로, 그리고 남은 값들에 대한 하한 B<sub>i</sub>를 받는다.
    2. 재귀 호출: BMSSP(l-1,B<sub>i</sub>,S<sub>i</sub>)를 호출해 (B'<sub>i</sub>,U<sub>i</sub>)를 얻고, U +\ U<sub>i</sub>.
    3. 간선 일괄 완화: 모든 $u\in U_{i}$ 의 나가는 간선 (u,v)를 완화. 새 후보거리 $d'=\hat{d}[u]+w_{uv}$ 가 유효(≤ $\hat{d}[v]$)하면,
        - $d' \in [B_{i}, B)$면 Insert로 D에 $\left\langle v, d' \right\rangle$ 추가,
        - $d' \in [B_{i}, B_{i})$ 면 임시 집합 K에 기록해 둔다.
    4. Batch Prepend: K에 모아둔 것들과, S<sub>i</sub> 중 $d[x] \in [B_{i}, B_{i})$ 인 것들을 Batch prepend로 한 번에 D 맨 앞에 삽입(값상 가장 작게)
    5. 종료 조건:
        - D가 비면 성공 실행 -> B' = B로 리턴.
        - |U| > k⋅2<sup>lt</sup>가 되면 부분 실행으로 조기 종료 -> $B' \gets B'_{i}$로 자른다.
5. 마무리 병합
- FindPivots가 돌려준 W 중 $\hat{d}[x] < B'$ 인 정점들을 U에 포함시켜 이번 레벨의 complete 집합을 정리한다.

---

### 해당 알고리즘이 빠른 이유에 대한 직관적 추론
- 각 레벨에서 정렬 비슷한 일은 하되, 진짜 정렬(힙에서 항등 수준의 log n per element)을 하지 않고, 극소 개수(≤2<sup>(l-1)t</sup>)만 부분 정렬 해서 재귀에 넘긴다.
- 동시에 k-step 완화로 Frontier를 축소해, 무거운 비용(Θ(t))을 치르는 대상(pivots)의 비율을 1/log<sup>Ω(1)</sup>n 수준으로 떨어져서 알고리즘의 최종 시간 복잡도는 O(m log<sup>2/3</sup>n)이 된다.