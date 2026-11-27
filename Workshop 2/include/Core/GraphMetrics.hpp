#pragma once
#include "QuantumGraph.hpp"
namespace snl {
struct GraphMetrics {
    std::size_t vertices=0,edges=0,beta0=0;
    std::int64_t beta1=0,euler=0;
    double averageDegree=0;
    bool eulerIdentity()const{return euler==static_cast<std::int64_t>(beta0)-beta1;}
};
inline GraphMetrics calculateMetrics(const QuantumGraph& graph){
    GraphMetrics m;m.vertices=graph.size();m.edges=graph.edgeCount();
    HashTable<std::uint64_t,bool> seen;
    graph.forEachVertex([&](const QuantumVertex& vertex){
        if(seen.contains(vertex.id))return;
        ++m.beta0;std::vector<std::uint64_t> stack{vertex.id};seen.insert(vertex.id,true);
        while(!stack.empty()){
            const auto id=stack.back();stack.pop_back();
            for(const auto& e:graph.findVertex(id)->edges){
                if(!graph.contains(e.targetId))throw std::logic_error("Dangling adjacency");
                if(!seen.contains(e.targetId)){seen.insert(e.targetId,true);stack.push_back(e.targetId);}
            }
        }
    });
    m.euler=static_cast<std::int64_t>(m.vertices)-static_cast<std::int64_t>(m.edges);
    m.beta1=static_cast<std::int64_t>(m.edges)-static_cast<std::int64_t>(m.vertices)+static_cast<std::int64_t>(m.beta0);
    m.averageDegree=m.vertices?2.0*m.edges/m.vertices:0;return m;
}
// Independently verifies degree sum and reciprocal adjacency records.
inline bool validateGraph(const QuantumGraph& graph){
    bool valid=true;std::size_t entries=0;HashTable<std::uint64_t,bool> logicalIds;
    graph.forEachVertex([&](const QuantumVertex& v){
        if(v.mass<=0||!std::isfinite(v.mass)||!finite(v.position))valid=false;
        HashTable<std::uint64_t,bool> targets;
        for(const auto& edge:v.edges){
            ++entries;
            if(edge.targetId==v.id||!targets.insert(edge.targetId,true)){valid=false;continue;}
            const auto* other=graph.findVertex(edge.targetId);
            if(!other){valid=false;continue;}
            bool reciprocal=false;
            for(const auto& back:other->edges)if(back.targetId==v.id&&back.id==edge.id&&back.spin==edge.spin&&back.restLength==edge.restLength&&back.stiffness==edge.stiffness){reciprocal=true;break;}
            if(!reciprocal)valid=false;
            if(v.id<edge.targetId&&!logicalIds.insert(edge.id,true))valid=false;
        }
    });
    return valid&&entries==2*graph.edgeCount()&&logicalIds.size()==graph.edgeCount();
}
}
