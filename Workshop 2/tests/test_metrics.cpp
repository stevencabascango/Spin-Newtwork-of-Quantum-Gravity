#include "Analysis/GraphMetrics.hpp"
#include <iostream>
#include <stdexcept>
#define CHECK(x) do {if(!(x))throw std::runtime_error("Failed: " #x);}while(false)
using namespace snl;
int main(){
    QuantumGraph g;auto m=calculateMetrics(g);CHECK(m.beta0==0&&m.beta1==0&&m.euler==0&&m.averageDegree==0);CHECK(validateGraph(g));
    for(int i=1;i<=5;++i)g.addVertex(i,{double(i)*60,0});
    for(int i=1;i<5;++i)g.addEdge(i,i+1);
    m=calculateMetrics(g);CHECK(m.beta0==1&&m.beta1==0&&m.euler==1);CHECK(m.averageDegree==1.6);CHECK(m.eulerIdentity());
    g.addEdge(5,1);m=calculateMetrics(g);CHECK(m.beta0==1&&m.beta1==1&&m.euler==0);
    for(int i=6;i<=8;++i){g.addVertex(i);}g.addEdge(6,7);g.addEdge(7,8);g.addEdge(8,6);
    m=calculateMetrics(g);CHECK(m.beta0==2&&m.beta1==2&&m.euler==0);CHECK(validateGraph(g));
    const auto before=m;CHECK(g.refineEdge(1,2,9));m=calculateMetrics(g);
    CHECK(m.vertices==before.vertices+1&&m.edges==before.edges+1);CHECK(m.beta0==before.beta0&&m.beta1==before.beta1&&m.euler==before.euler);
    CHECK(!g.hasEdge(1,2)&&g.hasEdge(1,9)&&g.hasEdge(9,2));CHECK(validateGraph(g));
    CHECK(!g.refineEdge(1,2,10));CHECK(!g.refineEdge(1,9,3));CHECK(g.size()==9);
    auto broken=g;broken.findVertex(1)->edges.clear();CHECK(!validateGraph(broken));
    QuantumGraph tetra;for(int i=1;i<=4;++i)tetra.addVertex(i);for(int i=1;i<=4;++i)for(int j=i+1;j<=4;++j)tetra.addEdge(i,j);
    m=calculateMetrics(tetra);CHECK(m.beta0==1&&m.beta1==3&&m.euler==-2);CHECK(validateGraph(tetra));
    std::cout<<"PASS: empty graph, tree, cycle, two disconnected cycles, K4, Euler identity, degree sum, reciprocal validation and invariant-preserving local refinement.\n";
}
