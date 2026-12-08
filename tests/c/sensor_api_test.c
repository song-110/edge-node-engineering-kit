#include "edgekit/sensor.h"

#include <assert.h>
#include <stdio.h>


typedef struct {
    int reads;
} test_context;


static edgekit_result test_probe(edgekit_sensor *sensor)
{
    return sensor->context == NULL ? EDGEKIT_ERR_PARAM : EDGEKIT_OK;
}


static edgekit_result test_init(edgekit_sensor *sensor)
{
    (void)sensor;
    return EDGEKIT_OK;
}


static edgekit_result test_read(
    edgekit_sensor *sensor,
    edgekit_sensor_value *value
)
{
    test_context *context = sensor->context;

    context->reads++;
    value->timestamp_us = (uint64_t)context->reads;
    value->value = 21.5;
    value->raw_value = 215;
    value->quality = 100u;
    value->status = EDGEKIT_SAMPLE_VALID;
    value->last_error = EDGEKIT_OK;
    return EDGEKIT_OK;
}


static edgekit_result test_self_test(edgekit_sensor *sensor)
{
    (void)sensor;
    return EDGEKIT_OK;
}


static edgekit_result test_deinit(edgekit_sensor *sensor)
{
    (void)sensor;
    return EDGEKIT_OK;
}


static const edgekit_sensor_ops test_ops = {
    .probe = test_probe,
    .init = test_init,
    .read = test_read,
    .self_test = test_self_test,
    .deinit = test_deinit
};


int main(void)
{
    edgekit_sensor sensor = {0};
    edgekit_sensor_value value = {0};
    test_context context = {0};

    sensor.timeout_ms = 20u;
    (void)snprintf(sensor.id, sizeof(sensor.id), "%s", "test.sensor.01");
    (void)snprintf(sensor.model, sizeof(sensor.model), "%s", "mock");
    sensor.context = &context;
    sensor.ops = &test_ops;

    assert(edgekit_sensor_read(&sensor, &value) == EDGEKIT_ERR_NOT_INIT);
    assert(edgekit_sensor_probe(&sensor) == EDGEKIT_OK);
    assert(edgekit_sensor_init(&sensor) == EDGEKIT_OK);
    assert(edgekit_sensor_self_test(&sensor) == EDGEKIT_OK);
    assert(edgekit_sensor_read(&sensor, &value) == EDGEKIT_OK);
    assert(value.status == EDGEKIT_SAMPLE_VALID);
    assert(value.value == 21.5);
    assert(context.reads == 1);
    assert(edgekit_sensor_deinit(&sensor) == EDGEKIT_OK);
    assert(edgekit_sensor_deinit(&sensor) == EDGEKIT_OK);
    puts("sensor_api_test: ok");
    return 0;
}
